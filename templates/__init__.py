"""
Templates package for File Transfer Server
"""
import os

TEMPLATE_DIR = os.path.dirname(__file__)


def render_template(template_name: str, context: dict = None) -> str:
    """Render template with context"""
    if context is None:
        context = {}
    
    template_path = os.path.join(TEMPLATE_DIR, template_name)
    
    if not os.path.exists(template_path):
        return f"<h1>Template not found: {template_name}</h1>"
    
    with open(template_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Support nested object access like {{current_user.username}} or {{stats.users.total}}
    import re
    pattern = r'\{\{([^}]+)\}\}'
    
    def replace_nested(match):
        path = match.group(1)
        parts = path.split('.')
        
        # Navigate through the nested structure
        value = context
        for part in parts:
            if isinstance(value, dict) and part in value:
                value = value[part]
            else:
                return ''  # Return empty string if path not found
        
        return str(value)
    
    content = re.sub(pattern, replace_nested, content)
    
    return content
