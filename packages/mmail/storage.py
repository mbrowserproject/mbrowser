"""
MMail storage layer.
Provides a MockStorageProvider for standalone demo/testing.
In production, the host app should inject its own StorageProvider via init_mmail() or inject_dependencies().
"""
import os
import json
import time
import uuid

class MockStorageProvider:
    """In-memory / file-based mock storage for demo and testing only."""
    
    def __init__(self, base_path=None):
        self.base_path = base_path or os.path.join(os.getcwd(), 'mmail_data')
        os.makedirs(self.base_path, exist_ok=True)
        self._emails = {}
        self._load()
    
    def _load(self):
        idx = os.path.join(self.base_path, 'emails.json')
        if os.path.exists(idx):
            with open(idx, 'r') as f:
                self._emails = json.load(f)
        else:
            self._emails = {}
    
    def _save(self):
        idx = os.path.join(self.base_path, 'emails.json')
        with open(idx, 'w') as f:
            json.dump(self._emails, f, indent=2, default=str)
    
    def list_emails(self, username, folder='inbox'):
        return self._emails.get(username, {}).get(folder, [])
    
    def send_email(self, from_user, to_user, subject, body, attachment_path=None):
        email_id = uuid.uuid4().hex[:8]
        email = {
            'id': email_id,
            'from': from_user,
            'to': to_user,
            'subject': subject,
            'body': body,
            'attachment': attachment_path,
            'timestamp': time.time(),
            'status': 'unread'
        }
        if to_user not in self._emails:
            self._emails[to_user] = {'inbox': [], 'trash': []}
        self._emails[to_user]['inbox'].append(email)
        self._save()
        return email_id
    
    def move_to_trash(self, username, email_id):
        if username in self._emails:
            inbox = self._emails[username].get('inbox', [])
            trash = self._emails[username].get('trash', [])
            for i, e in enumerate(inbox):
                if e.get('id') == email_id:
                    moved = inbox.pop(i)
                    moved['status'] = 'trashed'
                    trash.append(moved)
                    self._save()
                    return True
        return False
    
    def update_status(self, username, email_id, new_status):
        if username in self._emails:
            for folder in ['inbox', 'trash']:
                for e in self._emails[username].get(folder, []):
                    if e.get('id') == email_id:
                        e['status'] = new_status
                        self._save()
                        return True
        return False
