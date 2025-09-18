from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, PasswordField, FileField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime, timedelta
import os
import uuid
import secrets

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'nexus-social-platform-secret-key')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///nexus.db')
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Fix for PostgreSQL URL format
if app.config['SQLALCHEMY_DATABASE_URI'].startswith('postgres://'):
    app.config['SQLALCHEMY_DATABASE_URI'] = app.config['SQLALCHEMY_DATABASE_URI'].replace('postgres://', 'postgresql://', 1)

# Initialize extensions
db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to access Nexus.'

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'profiles'), exist_ok=True)
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'posts'), exist_ok=True)

# Database Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    bio = db.Column(db.Text)
    profile_picture = db.Column(db.String(200))
    cover_photo = db.Column(db.String(200))
    location = db.Column(db.String(100))
    website = db.Column(db.String(200))
    joined_date = db.Column(db.DateTime, default=datetime.utcnow)
    is_verified = db.Column(db.Boolean, default=False)
    reset_token = db.Column(db.String(100))
    reset_token_expiry = db.Column(db.DateTime)
    
    # Relationships
    posts = db.relationship('Post', backref='author', lazy=True, cascade='all, delete-orphan')
    likes = db.relationship('Like', backref='user', lazy=True, cascade='all, delete-orphan')
    comments = db.relationship('Comment', backref='author', lazy=True, cascade='all, delete-orphan')
    
    # Following system
    followed = db.relationship(
        'Follow', foreign_keys='Follow.follower_id',
        backref='follower', lazy='dynamic', cascade='all, delete-orphan'
    )
    followers = db.relationship(
        'Follow', foreign_keys='Follow.followed_id',
        backref='followed', lazy='dynamic', cascade='all, delete-orphan'
    )
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def follow(self, user):
        if not self.is_following(user):
            follow = Follow(follower_id=self.id, followed_id=user.id)
            db.session.add(follow)
    
    def unfollow(self, user):
        follow = self.followed.filter_by(followed_id=user.id).first()
        if follow:
            db.session.delete(follow)
    
    def is_following(self, user):
        return self.followed.filter_by(followed_id=user.id).first() is not None
    
    def get_follower_count(self):
        return self.followers.count()
    
    def get_following_count(self):
        return self.followed.count()
    
    def send_friend_request(self, user):
        if not self.has_sent_friend_request(user) and not self.is_friend(user):
            request = FriendRequest(sender_id=self.id, receiver_id=user.id)
            db.session.add(request)
    
    def has_sent_friend_request(self, user):
        return FriendRequest.query.filter_by(sender_id=self.id, receiver_id=user.id, status='pending').first() is not None
    
    def has_received_friend_request(self, user):
        return FriendRequest.query.filter_by(sender_id=user.id, receiver_id=self.id, status='pending').first() is not None
    
    def accept_friend_request(self, user):
        request = FriendRequest.query.filter_by(sender_id=user.id, receiver_id=self.id, status='pending').first()
        if request:
            request.status = 'accepted'
            # Create friendship
            friendship = Friendship(user1_id=min(self.id, user.id), user2_id=max(self.id, user.id))
            db.session.add(friendship)
    
    def decline_friend_request(self, user):
        request = FriendRequest.query.filter_by(sender_id=user.id, receiver_id=self.id, status='pending').first()
        if request:
            request.status = 'declined'
    
    def is_friend(self, user):
        return Friendship.query.filter(
            ((Friendship.user1_id == self.id) & (Friendship.user2_id == user.id)) |
            ((Friendship.user1_id == user.id) & (Friendship.user2_id == self.id))
        ).first() is not None
    
    def get_friends(self):
        friendships = Friendship.query.filter(
            (Friendship.user1_id == self.id) | (Friendship.user2_id == self.id)
        ).all()
        friends = []
        for friendship in friendships:
            if friendship.user1_id == self.id:
                friends.append(User.query.get(friendship.user2_id))
            else:
                friends.append(User.query.get(friendship.user1_id))
        return friends
    
    def get_pending_friend_requests(self):
        return FriendRequest.query.filter_by(receiver_id=self.id, status='pending').all()
    
    def get_unread_message_count(self):
        return Message.query.filter_by(receiver_id=self.id, is_read=False).count()
    
    def generate_reset_token(self):
        self.reset_token = secrets.token_urlsafe(32)
        self.reset_token_expiry = datetime.utcnow() + timedelta(hours=1)
        db.session.commit()
        return self.reset_token
    
    def verify_reset_token(self, token):
        if (self.reset_token == token and 
            self.reset_token_expiry and 
            datetime.utcnow() < self.reset_token_expiry):
            return True
        return False
    
    def clear_reset_token(self):
        self.reset_token = None
        self.reset_token_expiry = None
        db.session.commit()

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    image_path = db.Column(db.String(200))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    # Relationships
    likes = db.relationship('Like', backref='post', lazy=True, cascade='all, delete-orphan')
    comments = db.relationship('Comment', backref='post', lazy=True, cascade='all, delete-orphan')
    
    def get_like_count(self):
        return len(self.likes)
    
    def get_comment_count(self):
        return len(self.comments)
    
    def is_liked_by(self, user):
        return Like.query.filter_by(user_id=user.id, post_id=self.id).first() is not None

class Like(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)

class Follow(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    follower_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    followed_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

class FriendRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, accepted, declined
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    sender = db.relationship('User', foreign_keys=[sender_id], backref='sent_friend_requests')
    receiver = db.relationship('User', foreign_keys=[receiver_id], backref='received_friend_requests')

class Friendship(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user1_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    user2_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    user1 = db.relationship('User', foreign_keys=[user1_id])
    user2 = db.relationship('User', foreign_keys=[user2_id])

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    is_read = db.Column(db.Boolean, default=False)
    
    sender = db.relationship('User', foreign_keys=[sender_id], backref='sent_messages')
    receiver = db.relationship('User', foreign_keys=[receiver_id], backref='received_messages')

# Forms
class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Sign In')

class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=4, max=20)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    full_name = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=100)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    password2 = PasswordField('Repeat Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Register')

class PostForm(FlaskForm):
    content = TextAreaField('What\'s on your mind?', validators=[DataRequired(), Length(min=1, max=500)])
    image = FileField('Add Photo')
    submit = SubmitField('Post')

class ProfileForm(FlaskForm):
    full_name = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=100)])
    bio = TextAreaField('Bio', validators=[Length(max=200)])
    location = StringField('Location', validators=[Length(max=100)])
    website = StringField('Website', validators=[Length(max=200)])
    profile_picture = FileField('Profile Picture')
    cover_photo = FileField('Cover Photo')
    submit = SubmitField('Update Profile')

class MessageForm(FlaskForm):
    content = TextAreaField('Message', validators=[DataRequired(), Length(min=1, max=500)])
    submit = SubmitField('Send')

class ForgotPasswordForm(FlaskForm):
    email_or_username = StringField('Email or Username', validators=[DataRequired()])
    submit = SubmitField('Send Reset Instructions')

class ResetPasswordForm(FlaskForm):
    password = PasswordField('New Password', validators=[DataRequired(), Length(min=6)])
    password2 = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Reset Password')

class UsernameRecoveryForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    submit = SubmitField('Recover Username')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Routes
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('feed'))
    return render_template('landing.html')

@app.route('/feed')
@login_required
def feed():
    # Get posts from followed users and own posts
    followed_users = [f.followed_id for f in current_user.followed.all()]
    followed_users.append(current_user.id)
    
    posts = Post.query.filter(Post.user_id.in_(followed_users))\
                     .order_by(Post.timestamp.desc())\
                     .limit(50).all()
    
    # Get suggested users (recently registered users that current user doesn't follow or have friend relationship with)
    friends_ids = [f.user1_id if f.user2_id == current_user.id else f.user2_id 
                   for f in Friendship.query.filter(
                       (Friendship.user1_id == current_user.id) | 
                       (Friendship.user2_id == current_user.id)
                   ).all()]
    
    excluded_ids = followed_users + friends_ids
    suggested_users = User.query.filter(
        ~User.id.in_(excluded_ids)
    ).order_by(User.joined_date.desc()).limit(5).all()
    
    form = PostForm()
    return render_template('feed.html', posts=posts, form=form, suggested_users=suggested_users)

@app.route('/test')
def test():
    return "Mobile test successful!"

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('feed'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            return redirect(url_for('feed'))
        flash('Invalid username or password')
    
    return render_template('auth.html', form=form, is_login=True)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('feed'))
    
    form = RegistrationForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data).first():
            flash('Username already exists')
            return render_template('auth.html', form=form, is_login=False)
        
        if User.query.filter_by(email=form.email.data).first():
            flash('Email already registered')
            return render_template('auth.html', form=form, is_login=False)
        
        user = User(
            username=form.username.data,
            email=form.email.data,
            full_name=form.full_name.data
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful!')
        return redirect(url_for('login'))
    
    return render_template('auth.html', form=form, is_login=False)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/create_post', methods=['POST'])
@login_required
def create_post():
    form = PostForm()
    if form.validate_on_submit():
        post = Post(content=form.content.data, user_id=current_user.id)
        
        # Handle image upload
        if form.image.data:
            file = form.image.data
            if file.filename:
                filename = secure_filename(file.filename)
                unique_filename = f"{uuid.uuid4()}_{filename}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'posts', unique_filename)
                file.save(filepath)
                post.image_path = f"uploads/posts/{unique_filename}"
        
        db.session.add(post)
        db.session.commit()
        flash('Post created successfully!')
    
    return redirect(url_for('feed'))

@app.route('/profile/<username>')
@login_required
def profile(username):
    user = User.query.filter_by(username=username).first_or_404()
    posts = Post.query.filter_by(user_id=user.id).order_by(Post.timestamp.desc()).all()
    return render_template('profile.html', user=user, posts=posts)

@app.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    form = ProfileForm()
    if form.validate_on_submit():
        current_user.full_name = form.full_name.data
        current_user.bio = form.bio.data
        current_user.location = form.location.data
        current_user.website = form.website.data
        
        # Handle profile picture upload
        if form.profile_picture.data:
            file = form.profile_picture.data
            if file.filename:
                filename = secure_filename(file.filename)
                unique_filename = f"profile_{current_user.id}_{uuid.uuid4()}_{filename}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'profiles', unique_filename)
                file.save(filepath)
                current_user.profile_picture = f"uploads/profiles/{unique_filename}"
        
        # Handle cover photo upload
        if form.cover_photo.data:
            file = form.cover_photo.data
            if file.filename:
                filename = secure_filename(file.filename)
                unique_filename = f"cover_{current_user.id}_{uuid.uuid4()}_{filename}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'profiles', unique_filename)
                file.save(filepath)
                current_user.cover_photo = f"uploads/profiles/{unique_filename}"
        
        db.session.commit()
        flash('Profile updated successfully!')
        return redirect(url_for('profile', username=current_user.username))
    
    # Pre-populate form with current data
    form.full_name.data = current_user.full_name
    form.bio.data = current_user.bio
    form.location.data = current_user.location
    form.website.data = current_user.website
    
    return render_template('edit_profile.html', form=form)

@app.route('/follow/<username>')
@login_required
def follow(username):
    user = User.query.filter_by(username=username).first_or_404()
    if user == current_user:
        flash('You cannot follow yourself!')
        return redirect(url_for('profile', username=username))
    
    current_user.follow(user)
    db.session.commit()
    flash(f'You are now following {user.username}!')
    return redirect(url_for('profile', username=username))

@app.route('/unfollow/<username>')
@login_required
def unfollow(username):
    user = User.query.filter_by(username=username).first_or_404()
    if user == current_user:
        flash('You cannot unfollow yourself!')
        return redirect(url_for('profile', username=username))
    
    current_user.unfollow(user)
    db.session.commit()
    flash(f'You are no longer following {user.username}.')
    return redirect(url_for('profile', username=username))

@app.route('/like_post/<int:post_id>')
@login_required
def like_post(post_id):
    post = Post.query.get_or_404(post_id)
    
    if post.is_liked_by(current_user):
        # Unlike the post
        like = Like.query.filter_by(user_id=current_user.id, post_id=post_id).first()
        db.session.delete(like)
    else:
        # Like the post
        like = Like(user_id=current_user.id, post_id=post_id)
        db.session.add(like)
    
    db.session.commit()
    return jsonify({'likes': post.get_like_count(), 'liked': post.is_liked_by(current_user)})

@app.route('/add_comment/<int:post_id>', methods=['POST'])
@login_required
def add_comment(post_id):
    post = Post.query.get_or_404(post_id)
    content = request.form.get('content')
    
    if content:
        comment = Comment(content=content, user_id=current_user.id, post_id=post_id)
        db.session.add(comment)
        db.session.commit()
    
    return redirect(url_for('feed'))

@app.route('/explore')
@login_required
def explore():
    # Show recent posts from all users
    posts = Post.query.order_by(Post.timestamp.desc()).limit(50).all()
    return render_template('explore.html', posts=posts)

@app.route('/search')
@login_required
def search():
    query = request.args.get('q', '')
    users = []
    posts = []
    
    if query:
        users = User.query.filter(
            (User.username.contains(query)) | 
            (User.full_name.contains(query))
        ).limit(20).all()
        
        posts = Post.query.filter(Post.content.contains(query))\
                         .order_by(Post.timestamp.desc())\
                         .limit(20).all()
    
    return render_template('search.html', users=users, posts=posts, query=query)

@app.route('/send_friend_request/<username>')
@login_required
def send_friend_request(username):
    user = User.query.filter_by(username=username).first_or_404()
    if user == current_user:
        flash('You cannot send a friend request to yourself!')
        return redirect(url_for('profile', username=username))
    
    current_user.send_friend_request(user)
    db.session.commit()
    flash(f'Friend request sent to {user.full_name}!')
    return redirect(url_for('profile', username=username))

@app.route('/accept_friend_request/<username>')
@login_required
def accept_friend_request(username):
    user = User.query.filter_by(username=username).first_or_404()
    current_user.accept_friend_request(user)
    db.session.commit()
    flash(f'You are now friends with {user.full_name}!')
    return redirect(url_for('notifications'))

@app.route('/decline_friend_request/<username>')
@login_required
def decline_friend_request(username):
    user = User.query.filter_by(username=username).first_or_404()
    current_user.decline_friend_request(user)
    db.session.commit()
    flash(f'Friend request from {user.full_name} declined.')
    return redirect(url_for('notifications'))

@app.route('/notifications')
@login_required
def notifications():
    friend_requests = current_user.get_pending_friend_requests()
    return render_template('notifications.html', friend_requests=friend_requests)

@app.route('/messages')
@login_required
def messages():
    # Get conversations (unique users we've messaged with)
    sent_messages = db.session.query(Message.receiver_id).filter_by(sender_id=current_user.id).distinct()
    received_messages = db.session.query(Message.sender_id).filter_by(receiver_id=current_user.id).distinct()
    
    user_ids = set()
    for msg in sent_messages:
        user_ids.add(msg.receiver_id)
    for msg in received_messages:
        user_ids.add(msg.sender_id)
    
    conversations = []
    for user_id in user_ids:
        user = User.query.get(user_id)
        last_message = Message.query.filter(
            ((Message.sender_id == current_user.id) & (Message.receiver_id == user_id)) |
            ((Message.sender_id == user_id) & (Message.receiver_id == current_user.id))
        ).order_by(Message.timestamp.desc()).first()
        
        unread_count = Message.query.filter_by(
            sender_id=user_id, receiver_id=current_user.id, is_read=False
        ).count()
        
        conversations.append({
            'user': user,
            'last_message': last_message,
            'unread_count': unread_count
        })
    
    # Sort by last message timestamp
    conversations.sort(key=lambda x: x['last_message'].timestamp if x['last_message'] else datetime.min, reverse=True)
    
    return render_template('messages.html', conversations=conversations)

@app.route('/chat/<username>')
@login_required
def chat(username):
    user = User.query.filter_by(username=username).first_or_404()
    
    # Mark messages as read
    Message.query.filter_by(sender_id=user.id, receiver_id=current_user.id, is_read=False).update({'is_read': True})
    db.session.commit()
    
    # Get messages between users
    messages = Message.query.filter(
        ((Message.sender_id == current_user.id) & (Message.receiver_id == user.id)) |
        ((Message.sender_id == user.id) & (Message.receiver_id == current_user.id))
    ).order_by(Message.timestamp.asc()).all()
    
    form = MessageForm()
    return render_template('chat.html', user=user, messages=messages, form=form)

@app.route('/send_message/<username>', methods=['POST'])
@login_required
def send_message(username):
    user = User.query.filter_by(username=username).first_or_404()
    form = MessageForm()
    
    if form.validate_on_submit():
        message = Message(
            sender_id=current_user.id,
            receiver_id=user.id,
            content=form.content.data
        )
        db.session.add(message)
        db.session.commit()
        flash('Message sent!')
    
    return redirect(url_for('chat', username=username))

@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if current_user.is_authenticated:
        return redirect(url_for('feed'))
    
    form = ForgotPasswordForm()
    if form.validate_on_submit():
        # Find user by email or username
        user = User.query.filter(
            (User.email == form.email_or_username.data) | 
            (User.username == form.email_or_username.data)
        ).first()
        
        if user:
            token = user.generate_reset_token()
            # In a real app, you would send an email here
            # For demo purposes, we'll show the reset link
            reset_url = url_for('reset_password', token=token, _external=True)
            flash(f'Password reset instructions have been sent. For demo purposes, use this link: {reset_url}', 'info')
        else:
            flash('No account found with that email or username.', 'error')
        
        return redirect(url_for('login'))
    
    return render_template('forgot_password.html', form=form)

@app.route('/reset_password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    if current_user.is_authenticated:
        return redirect(url_for('feed'))
    
    user = User.query.filter_by(reset_token=token).first()
    if not user or not user.verify_reset_token(token):
        flash('Invalid or expired reset token.', 'error')
        return redirect(url_for('forgot_password'))
    
    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.password_hash = generate_password_hash(form.password.data)
        user.clear_reset_token()
        flash('Your password has been reset successfully!', 'success')
        return redirect(url_for('login'))
    
    return render_template('reset_password.html', form=form)

@app.route('/username_recovery', methods=['GET', 'POST'])
def username_recovery():
    if current_user.is_authenticated:
        return redirect(url_for('feed'))
    
    form = UsernameRecoveryForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user:
            # In a real app, you would send an email here
            # For demo purposes, we'll show the username
            flash(f'Your username is: {user.username}', 'info')
        else:
            flash('No account found with that email address.', 'error')
        
        return redirect(url_for('login'))
    
    return render_template('username_recovery.html', form=form)

@app.route('/get_users_for_share')
@login_required
def get_users_for_share():
    # Get all users except the current user
    users = User.query.filter(User.id != current_user.id).all()
    users_data = []
    
    for user in users:
        users_data.append({
            'id': user.id,
            'username': user.username,
            'full_name': user.full_name,
            'profile_picture': user.profile_picture
        })
    
    return jsonify({'users': users_data})

@app.route('/share_post', methods=['POST'])
@login_required
def share_post():
    try:
        data = request.get_json()
        post_id = data.get('post_id')
        user_ids = data.get('user_ids', [])
        
        if not post_id or not user_ids:
            return jsonify({'success': False, 'error': 'Missing post_id or user_ids'})
        
        # Get the post
        post = Post.query.get(post_id)
        if not post:
            return jsonify({'success': False, 'error': 'Post not found'})
        
        # Create messages to share the post with selected users
        shared_count = 0
        for user_id in user_ids:
            user = User.query.get(user_id)
            if user:
                # Create a message with the shared post content
                share_message = f"📤 {current_user.full_name} shared a post with you:\n\n\"{post.content}\"\n\n- Originally posted by @{post.author.username}"
                
                message = Message(
                    sender_id=current_user.id,
                    receiver_id=user_id,
                    content=share_message
                )
                db.session.add(message)
                shared_count += 1
        
        db.session.commit()
        return jsonify({'success': True, 'shared_count': shared_count})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)})

# Create database tables
with app.app_context():
    db.create_all()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
