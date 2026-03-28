"""
Templates package for File Transfer Server
"""
import os
from jinja2 import Environment, FileSystemLoader

TEMPLATE_DIR = os.path.dirname(__file__)

# Initialize Jinja2 environment
env = Environment(
    loader=FileSystemLoader(TEMPLATE_DIR),
    autoescape=True
)


def render_template(template_name: str, context: dict = None) -> str:
    """Render template with context using Jinja2"""
    if context is None:
        context = {}
    
    try:
        template = env.get_template(template_name)
        return template.render(**context)
    except Exception as e:
        return f"<h1>Template error: {str(e)}</h1>"
