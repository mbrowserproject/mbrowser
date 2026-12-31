"""
MDrive Storage Management Module
Handles file storage, directory management, and quota enforcement
"""

import os
import shutil
from pathlib import Path
from typing import Optional, Tuple

class StorageError(Exception):
    """Custom exception for storage-related errors"""
    pass

class QuotaExceededError(StorageError):
    """Raised when user quota is exceeded"""
    pass

class StorageManager:
    """Manages user file storage with directory safety and quota control"""
    
    def __init__(self, base_storage_path: str, max_quota_bytes: int = 1073741824):
        """
        Initialize storage manager
        
        Args:
            base_storage_path: Base directory for all user storage
            max_quota_bytes: Default maximum quota per user (default: 1GB)
        """
        self.base_storage_path = Path(base_storage_path)
        self.max_quota_bytes = max_quota_bytes
        self._ensure_base_dir()
    
    def _ensure_base_dir(self):
        """Ensure base storage directory exists"""
        self.base_storage_path.mkdir(parents=True, exist_ok=True)
    
    def get_user_dir(self, user_id: str) -> Path:
        """
        Get user's storage directory, creating it if necessary
        
        Args:
            user_id: Unique user identifier
            
        Returns:
            Path to user's directory
        """
        user_dir = self.base_storage_path / user_id
        
        # FIX #1: Directory safety - ensure directory exists before accessing
        user_dir.mkdir(parents=True, exist_ok=True)
        
        return user_dir
    
    def get_user_used_bytes(self, user_id: str) -> int:
        """
        Calculate total bytes used by user
        
        Args:
            user_id: Unique user identifier
            
        Returns:
            Total bytes used by user
        """
        user_dir = self.get_user_dir(user_id)
        total_bytes = 0
        
        for file_path in user_dir.rglob('*'):
            if file_path.is_file():
                total_bytes += file_path.stat().st_size
        
        return total_bytes
    
    def check_quota(self, user_id: str, additional_bytes: int = 0) -> Tuple[bool, int, int]:
        """
        Check if user can upload additional_bytes without exceeding quota
        
        Args:
            user_id: Unique user identifier
            additional_bytes: Additional bytes to check for quota compliance
            
        Returns:
            Tuple of (can_upload, current_usage, quota_limit)
            
        Raises:
            QuotaExceededError: If upload would exceed quota
        """
        current_usage = self.get_user_used_bytes(user_id)
        quota_limit = self.max_quota_bytes
        
        if current_usage + additional_bytes > quota_limit:
            raise QuotaExceededError(
                f"سهمیه شما تکمیل شده است. "
                f"استفاده فعلی: {self._format_bytes(current_usage)} از {self._format_bytes(quota_limit)}"
            )
        
        return True, current_usage, quota_limit
    
    def save_file(self, user_id: str, filename: str, file_data: bytes) -> str:
        """
        Save file with quota enforcement
        
        Args:
            user_id: Unique user identifier
            filename: Name of the file to save
            file_data: Binary file data
            
        Returns:
            Path to saved file
            
        Raises:
            QuotaExceededError: If file would exceed quota
            StorageError: For other storage-related errors
        """
        # FIX #2: Check quota before saving
        file_size = len(file_data)
        self.check_quota(user_id, file_size)
        
        # Ensure user directory exists
        user_dir = self.get_user_dir(user_id)
        
        # Sanitize filename to prevent directory traversal
        safe_filename = self._sanitize_filename(filename)
        file_path = user_dir / safe_filename
        
        try:
            file_path.write_bytes(file_data)
            return str(file_path)
        except Exception as e:
            raise StorageError(f"خطا در ذخیره فایل: {str(e)}")
    
    def list_user_files(self, user_id: str) -> list:
        """
        List all files for a user
        
        Args:
            user_id: Unique user identifier
            
        Returns:
            List of file information dictionaries
        """
        # FIX #1: Ensure directory exists before listing
        user_dir = self.get_user_dir(user_id)
        
        files = []
        for file_path in user_dir.rglob('*'):
            if file_path.is_file():
                stat = file_path.stat()
                files.append({
                    'name': file_path.name,
                    'path': str(file_path),
                    'size': stat.st_size,
                    'modified': stat.st_mtime
                })
        
        return files
    
    def delete_file(self, user_id: str, filename: str) -> bool:
        """
        Delete a file from user storage
        
        Args:
            user_id: Unique user identifier
        """
        user_dir = self.get_user_dir(user_id)
        
        # Sanitize filename
        safe_filename = self._sanitize_filename(filename)
        file_path = user_dir / safe_filename
        
        try:
            if file_path.exists():
                file_path.unlink()
                return True
            return False
        except Exception:
            return False
    
    def get_storage_info(self, user_id: str) -> dict:
        """
        Get storage information for a user
        
        Args:
            user_id: Unique user identifier
            
        Returns:
            Dictionary with storage statistics
        """
        used_bytes = self.get_user_used_bytes(user_id)
        quota_limit = self.max_quota_bytes
        
        return {
            'user_id': user_id,
            'used_bytes': used_bytes,
            'quota_bytes': quota_limit,
            'available_bytes': max(0, quota_limit - used_bytes),
            'usage_percentage': (used_bytes / quota_limit) * 100 if quota_limit > 0 else 0
        }
    
    def _sanitize_filename(self, filename: str) -> str:
        """
        Sanitize filename to prevent directory traversal and other issues
        
        Args:
            filename: Original filename
            
        Returns:
            Sanitized filename
        """
        # Remove path separators and dangerous characters
        sanitized = "".join(c for c in filename if c.isalnum() or c in "._- ").strip()
        
        # Ensure filename is not empty
        if not sanitized:
            sanitized = "unnamed_file"
        
        # Limit length
        if len(sanitized) > 255:
            name, ext = os.path.splitext(sanitized)
            sanitized = name[:255-len(ext)] + ext
        
        return sanitized
    
    def _format_bytes(self, bytes_count: int) -> str:
        """
        Format bytes into human-readable string
        
        Args:
            bytes_count: Number of bytes
            
        Returns:
            Human-readable size string
        """
        for unit in ['B', 'KB', 'MB', 'GB']:
            if bytes_count < 1024.0:
                return f"{bytes_count:.1f} {unit}"
            bytes_count /= 1024.0
        return f"{bytes_count:.1f} TB"
    
    def cleanup_empty_dirs(self, user_id: str):
        """
        Clean up empty directories for a user
        
        Args:
            user_id: Unique user identifier
        """
        user_dir = self.get_user_dir(user_id)
        
        for dir_path in sorted(user_dir.rglob('*'), key=lambda p: len(p.parts), reverse=True):
            if dir_path.is_dir() and not any(dir_path.iterdir()):
                dir_path.rmdir()

# Global storage manager instance
_storage_manager: Optional[StorageManager] = None

def init_storage(base_path: str, quota_bytes: int = 1073741824):
    """Initialize global storage manager"""
    global _storage_manager
    _storage_manager = StorageManager(base_path, quota_bytes)
    return _storage_manager

def get_storage_manager() -> StorageManager:
    """Get global storage manager instance"""
    global _storage_manager
    if _storage_manager is None:
        # Default initialization
        _storage_manager = StorageManager("/tmp/mdrive_storage")
    return _storage_manager
