#!/usr/bin/env python3
"""
Admin Account Creator - Special script for creating admin accounts
Usage: python create_admin.py
"""
import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db.database import user_db


def create_admin_account():
    """Create admin account interactively"""
    print("=" * 50)
    print("Admin Account Creator")
    print("=" * 50)
    print()
    
    # Get admin credentials
    username = input("Enter admin username: ").strip()
    if not username:
        print("❌ Username cannot be empty!")
        return False
    
    email = input("Enter admin email: ").strip()
    if not email:
        print("❌ Email cannot be empty!")
        return False
    
    password = input("Enter admin password: ").strip()
    if not password:
        print("❌ Password cannot be empty!")
        return False
    
    confirm_password = input("Confirm admin password: ").strip()
    if password != confirm_password:
        print("❌ Passwords do not match!")
        return False
    
    # Create admin account
    print()
    print("Creating admin account...")
    result = user_db.create_user(username, email, password, role='admin')
    
    if result['success']:
        print(f"✅ Admin account '{username}' created successfully!")
        print(f"   User ID: {result['user_id']}")
        return True
    else:
        print(f"❌ Failed to create admin account: {result['error']}")
        return False


def create_admin_with_params(username: str, email: str, password: str):
    """Create admin account with provided parameters"""
    print("=" * 50)
    print("Admin Account Creator")
    print("=" * 50)
    print()
    
    # Create admin account
    print(f"Creating admin account '{username}'...")
    result = user_db.create_user(username, email, password, role='admin')
    
    if result['success']:
        print(f"✅ Admin account '{username}' created successfully!")
        print(f"   User ID: {result['user_id']}")
        return True
    else:
        print(f"❌ Failed to create admin account: {result['error']}")
        return False


if __name__ == '__main__':
    # Check if arguments are provided
    if len(sys.argv) == 4:
        # Usage: python create_admin.py <username> <email> <password>
        username = sys.argv[1]
        email = sys.argv[2]
        password = sys.argv[3]
        create_admin_with_params(username, email, password)
    elif len(sys.argv) == 1:
        # Interactive mode
        create_admin_account()
    else:
        print("Usage:")
        print("  Interactive mode: python create_admin.py")
        print("  With parameters: python create_admin.py <username> <email> <password>")
        print()
        print("Example:")
        print("  python create_admin.py admin admin@example.com admin123")
        sys.exit(1)
