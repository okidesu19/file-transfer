#!/usr/bin/env python3
"""
Test script to verify template nested object access
"""
import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from templates import render_template

# Test context with nested object (2 levels deep)
context = {
    'title': 'Test App',
    'current_user': {
        'username': 'admin',
        'email': 'admin@example.com',
        'role': 'admin'
    },
    'stats': {
        'users': {
            'total': 10,
            'active': 8
        },
        'files': {
            'total_files': 25
        }
    }
}

# Test template content
test_template = """
<!DOCTYPE html>
<html>
<head>
    <title>{{title}}</title>
</head>
<body>
    <h1>Welcome {{current_user.username}}!</h1>
    <p>Email: {{current_user.email}}</p>
    <p>Role: {{current_user.role}}</p>
    <p>Total Users: {{stats.users.total}}</p>
    <p>Active Users: {{stats.users.active}}</p>
    <p>Total Files: {{stats.files.total_files}}</p>
</body>
</html>
"""

# Write test template
with open('templates/test.html', 'w') as f:
    f.write(test_template)

# Render template
result = render_template('test.html', context)

print("Rendered template:")
print(result)

# Clean up
os.remove('templates/test.html')

# Verify the result
errors = []
if '{{current_user.username}}' in result:
    errors.append('{{current_user.username}} not replaced')
if '{{stats.users.total}}' in result:
    errors.append('{{stats.users.total}} not replaced')
if '{{stats.users.active}}' in result:
    errors.append('{{stats.users.active}} not replaced')
if '{{stats.files.total_files}}' in result:
    errors.append('{{stats.files.total_files}} not replaced')

if not errors and 'admin' in result and '10' in result and '8' in result and '25' in result:
    print("\n✅ Template nested object access is working correctly!")
else:
    print("\n❌ Template nested object access is NOT working!")
    if errors:
        print(f"   Errors: {', '.join(errors)}")
