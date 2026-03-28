# File Transfer Server - Enhanced Version

A modern, feature-rich file transfer server with SQLite database, authentication, and advanced management capabilities.

## 🚀 Features

### 1. Security & Authentication
- User registration and login system
- Session-based authentication with secure tokens
- Password hashing with salt
- Account lockout after failed login attempts
- Role-based access control (admin, user, viewer)
- Session timeout management

### 2. Enhanced Upload & Download
- Drag & drop file upload
- Multiple file upload support
- Large file support (up to 10GB)
- Real-time upload progress tracking
- Download speed calculation
- Folder download as ZIP
- Download tracking and statistics

### 3. Search & Organization
- File search functionality
- File categorization by type
- Tag system for file organization
- Recent files tracking
- Popular files (most downloaded)
- File type filtering

### 4. Preview & Interaction
- Image preview support
- Video preview support
- Audio preview support
- Text file preview
- PDF preview
- File information display

### 5. Administration & Management
- Admin dashboard with statistics
- User management (create, edit, delete)
- File management (view, delete)
- Activity logging
- System settings configuration
- Data export functionality

### 6. Enhanced UI/UX
- Modern, responsive design
- Dark theme with gradient accents
- Smooth animations and transitions
- Mobile-friendly interface
- Real-time updates
- Toast notifications

### 7. Analytics & Reporting
- Upload trends visualization
- Download trends visualization
- File type distribution charts
- Activity by hour analysis
- Top uploaders report
- Most downloaded files report
- Storage usage tracking

## 📁 Project Structure

```
file-transfer/
├── db/
│   ├── schema.sql          # Database schema
│   └── database.py         # Database operations
├── routes/
│   ├── __init__.py         # Routes package
│   ├── auth.py             # Authentication routes
│   ├── search.py           # Search functionality
│   ├── preview.py          # File preview
│   ├── admin.py            # Admin operations
│   └── analytics.py        # Analytics & reports
├── templates/
│   ├── __init__.py         # Template engine
│   ├── base.html           # Base template
│   ├── login.html          # Login page
│   ├── register.html       # Registration page
│   ├── dashboard.html      # Main dashboard
│   └── admin/
│       ├── dashboard.html  # Admin dashboard
│       ├── users.html      # User management
│       ├── files.html      # File management
│       ├── analytics.html  # Analytics page
│       └── settings.html   # System settings
├── static/
│   ├── css/
│   │   └── style.css       # Main stylesheet
│   └── js/
│       ├── app.js          # Main JavaScript
│       └── analytics.js    # Analytics charts
├── config.py               # Configuration
├── utils.py                # Utility functions
├── file_manager.py         # File operations
├── upload_handler.py       # Upload handling
├── download_handler.py     # Download handling
├── server.py               # Main server
└── README.md               # This file
```

## 🛠️ Installation

### Prerequisites
- Python 3.7 or higher
- No external dependencies required (uses only standard library)

### Setup

1. Clone or download the project:
```bash
cd /path/to/file-transfer
```

2. Create upload directory:
```bash
mkdir -p /home/tan/Unduhan/Uploads
```

3. Run the server:
```bash
python3 server.py
```

4. Access the application:
```
http://localhost:8012
```

## 🔑 Default Credentials

- **Username:** admin
- **Password:** admin123
- **Role:** admin

⚠️ **Important:** Change the default password after first login!

## 📊 Database

The application uses SQLite database stored in `db/filetransfer.db`. The database includes:

- **users** - User accounts and authentication
- **sessions** - Active user sessions
- **files** - Uploaded file records
- **folders** - Folder structure
- **download_logs** - Download tracking
- **upload_logs** - Upload tracking
- **activity_logs** - User activity tracking
- **shared_links** - File sharing links
- **tags** - File tags
- **file_tags** - File-tag relationships
- **settings** - System settings

## ⚙️ Configuration

Edit `config.py` to customize:

- **PORT** - Server port (default: 8012)
- **UPLOAD_DIR** - Upload directory path
- **MAX_UPLOAD_SIZE** - Maximum file size (default: 10GB)
- **SESSION_TIMEOUT** - Session timeout (default: 24 hours)
- **MAX_LOGIN_ATTEMPTS** - Failed login attempts before lockout
- **LOCKOUT_DURATION** - Account lockout duration

## 🔌 API Endpoints

### Authentication
- `POST /login` - User login
- `POST /register` - User registration
- `GET /logout` - User logout

### Files
- `GET /api/files?path=` - List files and folders
- `POST /upload` - Upload files
- `GET /download/{filename}/{path}` - Download file
- `GET /download-folder/{folder}/{path}` - Download folder as ZIP
- `POST /api/create-folder` - Create folder
- `POST /api/delete` - Delete file or folder
- `POST /api/rename` - Rename file or folder

### Search
- `GET /api/search?q=` - Search files

### Admin
- `GET /api/admin/stats` - Get dashboard statistics
- `GET /api/admin/users` - List all users
- `POST /api/admin/user/update` - Update user
- `POST /api/admin/user/delete` - Delete user
- `GET /api/admin/files` - List all files
- `POST /api/admin/file/delete` - Delete file

### Analytics
- `GET /api/analytics/trends?days=30` - Upload trends
- `GET /api/analytics/downloads?days=30` - Download trends
- `GET /api/analytics/file-types` - File type distribution
- `GET /api/analytics/hourly` - Activity by hour
- `GET /api/analytics/top-uploaders` - Top uploaders
- `GET /api/analytics/top-downloaded` - Most downloaded files

## 🎨 UI Features

### Dashboard
- File upload with drag & drop
- Real-time progress tracking
- File and folder listing
- Breadcrumb navigation
- Quick actions (create folder, delete, download)

### Admin Panel
- System statistics overview
- User management interface
- File management interface
- Analytics charts and reports
- System settings configuration

### Responsive Design
- Works on desktop, tablet, and mobile
- Adaptive layout for different screen sizes
- Touch-friendly interface

## 🔒 Security Features

1. **Password Security**
   - SHA-256 hashing with salt
   - Minimum 8 characters
   - Requires uppercase, lowercase, and number

2. **Session Security**
   - Secure random session tokens
   - Configurable session timeout
   - Automatic session cleanup

3. **Account Protection**
   - Account lockout after failed attempts
   - Configurable lockout duration
   - Login attempt tracking

4. **File Security**
   - Directory traversal prevention
   - Filename sanitization
   - Blocked dangerous extensions
   - Path validation

## 📈 Analytics Features

1. **Upload Trends**
   - Daily upload counts
   - Upload size tracking
   - 30-day trend visualization

2. **Download Trends**
   - Daily download counts
   - Download tracking
   - 30-day trend visualization

3. **File Statistics**
   - File type distribution
   - Storage usage by type
   - Most popular file types

4. **User Activity**
   - Activity by hour
   - Activity by day
   - Top uploaders
   - Most active users

## 🛡️ Best Practices

1. **Regular Backups**
   - Backup `db/filetransfer.db` regularly
   - Export data using admin panel

2. **Security**
   - Change default admin password
   - Use strong passwords
   - Monitor activity logs

3. **Maintenance**
   - Clean expired sessions periodically
   - Clean old activity logs
   - Monitor storage usage

4. **Performance**
   - Regular database optimization
   - Monitor upload/download speeds
   - Check server logs for errors

## 🐛 Troubleshooting

### Server won't start
- Check if port 8012 is available
- Verify Python version (3.7+)
- Check file permissions

### Upload fails
- Check file size limits
- Verify upload directory permissions
- Check blocked extensions

### Database errors
- Ensure `db/` directory exists
- Check file permissions
- Verify SQLite installation

### Login issues
- Clear browser cookies
- Check username/password
- Verify account is not locked

## 📝 License

This project is open source and available for personal and commercial use.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues.

## 📞 Support

For issues and questions, please open an issue on the project repository.

---

**Version:** 2.0.0  
**Last Updated:** 2026  
**Author:** File Transfer Server Team
