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
    
    # Simple template variable replacement
    for key, value in context.items():
        placeholder = '{{' + key + '}}'
        content = content.replace(placeholder, str(value))
    
    return content
