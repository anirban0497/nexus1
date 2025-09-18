# Nexus - Connect Beyond Boundaries

A modern, feature-rich social media platform built with Flask. Nexus allows users to connect, share posts, follow each other, and engage through likes and comments.

## Features

### 🔐 Authentication & User Management
- User registration and login
- Secure password hashing
- Profile customization with bio, location, website
- Profile and cover photo uploads
- User verification badges

### 📱 Social Features
- Create and share posts with text and images
- Like and comment on posts
- Follow/unfollow other users
- Real-time feed updates
- User profiles with post history
- Search functionality for users and posts

### 🎨 Modern UI/UX
- Responsive design with Bootstrap 5
- Beautiful gradient themes
- Interactive animations and hover effects
- Mobile-friendly interface
- Clean, modern typography with Inter font

### 🔍 Discovery
- Explore page for discovering new content
- Search users and posts
- Trending topics and suggestions
- User recommendations

## Tech Stack

- **Backend**: Flask, SQLAlchemy, Flask-Login
- **Database**: PostgreSQL
- **Frontend**: Bootstrap 5, jQuery, Font Awesome
- **File Uploads**: Werkzeug secure file handling
- **Forms**: Flask-WTF, WTForms

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd nexus-social-platform
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Run the application:
```bash
python app.py
```

5. Open your browser and navigate to `http://127.0.0.1:5000`

## Project Structure

```
nexus-social-platform/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── README.md             # Project documentation
├── templates/            # HTML templates
│   ├── base.html         # Base template with navigation
│   ├── landing.html      # Landing page
│   ├── auth.html         # Login/Register forms
│   ├── feed.html         # Main feed page
│   ├── profile.html      # User profile page
│   ├── edit_profile.html # Profile editing form
│   ├── explore.html      # Discover new content
│   └── search.html       # Search results page
└── static/               # Static files
    └── uploads/          # User uploaded files
        ├── profiles/     # Profile pictures and covers
        └── posts/        # Post images
```

## Database Models

### User
- Basic info (username, email, full name)
- Profile customization (bio, location, website, photos)
- Authentication (password hash)
- Social stats (followers, following)

### Post
- Content and optional image
- Timestamp and author
- Engagement metrics (likes, comments)

### Like & Comment
- User interactions with posts
- Timestamps for activity tracking

### Follow
- User relationship management
- Follower/following system

## Key Features Explained

### Authentication System
- Secure user registration and login
- Password hashing with Werkzeug
- Session management with Flask-Login
- Form validation with WTForms

### Social Interactions
- Post creation with text and image support
- Real-time like/unlike functionality
- Comment system on posts
- Follow/unfollow user relationships

### File Upload System
- Secure file handling with unique filenames
- Separate directories for different file types
- Image optimization and validation
- Profile picture and cover photo support

### Search & Discovery
- Full-text search across users and posts
- Explore page for content discovery
- User suggestions and recommendations
- Trending topics display

## API Endpoints

### Authentication
- `GET/POST /login` - User login
- `GET/POST /register` - User registration
- `GET /logout` - User logout

### Main Pages
- `GET /` - Landing page
- `GET /feed` - Main feed (authenticated)
- `GET /explore` - Explore content
- `GET /search` - Search results

### User Management
- `GET /profile/<username>` - View user profile
- `GET/POST /edit_profile` - Edit profile

### Social Actions
- `POST /create_post` - Create new post
- `GET /like_post/<id>` - Like/unlike post
- `POST /add_comment/<id>` - Add comment
- `GET /follow/<username>` - Follow user
- `GET /unfollow/<username>` - Unfollow user

## Customization

### Styling
The application uses CSS custom properties for easy theming:
```css
:root {
    --nexus-primary: #6366f1;
    --nexus-secondary: #8b5cf6;
    --nexus-accent: #06b6d4;
    /* ... more variables */
}
```

### Database
To use a different database, update the `SQLALCHEMY_DATABASE_URI` in `app.py`:
```python
app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://user:pass@localhost/nexus'
```

## Security Features

- CSRF protection with Flask-WTF
- Secure file uploads with filename sanitization
- Password hashing with Werkzeug
- SQL injection prevention with SQLAlchemy ORM
- XSS protection through template escaping

## Future Enhancements

- Real-time notifications
- Direct messaging system
- Advanced search filters
- Content moderation tools
- API for mobile apps
- Email verification
- Two-factor authentication
- Advanced privacy controls

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is open source and available under the MIT License.

## Support

For questions or issues, please open an issue on the repository or contact the development team.

---

**Nexus** - Where meaningful connections flourish. 🌐✨
