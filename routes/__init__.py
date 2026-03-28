"""
Routes package for File Transfer Server
"""
from routes.auth import auth_handler
from routes.search import search_handler
from routes.preview import preview_handler, interaction_handler
from routes.admin import admin_handler
from routes.analytics import analytics_handler

__all__ = [
    'auth_handler',
    'search_handler',
    'preview_handler',
    'interaction_handler',
    'admin_handler',
    'analytics_handler'
]
