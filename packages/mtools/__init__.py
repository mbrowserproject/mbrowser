"""MTools Package - Iranian Web Toolbox"""
from flask import Blueprint

mtools_bp = Blueprint("mtools", __name__, 
                      url_prefix="/mtools",
                      template_folder="templates",
                      static_folder="static",
                      static_url_path="/mtools/static")

from mtools import routes

__version__ = "3.0.0"
__all__ = ["mtools_bp"]
