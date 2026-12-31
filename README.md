# MBrowser Web Application

A modern web browser suite with integrated tools for network, file management, email, office documents, and media streaming.

## Project Structure

- `app.py`: Main Flask application entry point
- `requirements.txt`: Python dependencies
- `wsgi.py`: WSGI entry point for production deployment
- `static/`: Static assets (CSS, JS)
- `templates/`: HTML templates
- `packages/`: Core modules for different functionalities

## Modules

- **mbrowser_network**: Network utilities and tools
- **mdrive**: File management and storage
- **mmail**: Email client functionality
- **moffice**: Office document integration
- **msearch**: Search engine integration
- **mtools**: Additional utilities
- **video**: Video streaming and management

## Installation

1. Clone the repository:
```bash
git clone https://github.com/mbrowserproject/mbrowser.git
cd mbrowser
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Run the application:
```bash
python app.py
```

## Deployment

For production deployment, use a WSGI server:

```bash
gunicorn -w 4 -b 0.0.0.0:5000 wsgi:app
```

## License

This project is part of the MBrowser suite.
