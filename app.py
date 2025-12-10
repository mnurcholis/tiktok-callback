"""
TikTok OAuth Callback Server
Minimal app hanya untuk handle TikTok callback
"""

from flask import Flask, request, redirect, session, jsonify
import requests
import os
import urllib.parse
import uuid

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'your-secret-key-here-change-me')

# TikTok Configuration - Set via environment variables di Railway
TIKTOK_CLIENT_KEY = os.environ.get('TIKTOK_CLIENT_KEY', 'awezq2zlsd6f7nir')
TIKTOK_CLIENT_SECRET = os.environ.get('TIKTOK_CLIENT_SECRET', 'ivfdM0gwnEyujpOxM3PvQFJrxCP5845U')
TIKTOK_REDIRECT_URI = os.environ.get('TIKTOK_REDIRECT_URI', '')

# Storage untuk token
tokens_storage = {}


@app.route('/')
def index():
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>TikTok OAuth Server</title>
        <meta name="tiktok-developers-site-verification" content="EZgif3TLZ43Yc1BopBqXJiiiB7pGO0xl">
        <style>
            body { font-family: Arial; background: #1a1a2e; color: white; padding: 40px; text-align: center; }
            h1 { color: #00f2ea; }
            a { color: #ff0050; text-decoration: none; padding: 10px 20px; border: 1px solid #ff0050; display: inline-block; margin-top: 20px; }
        </style>
    </head>
    <body>
        <h1>TikTok OAuth Server</h1>
        <p>Server untuk handle TikTok OAuth callback</p>
        <a href="/tiktok/auth">Login dengan TikTok</a>
    </body>
    </html>
    '''


@app.route('/tiktok/auth')
def tiktok_auth():
    state = str(uuid.uuid4())
    session['tiktok_state'] = state
    
    redirect_uri = TIKTOK_REDIRECT_URI or request.url_root.rstrip('/') + '/tiktok/callback'
    
    params = {
        'client_key': TIKTOK_CLIENT_KEY,
        'response_type': 'code',
        'scope': 'user.info.basic,video.upload',
        'redirect_uri': redirect_uri,
        'state': state
    }
    
    auth_url = f"https://www.tiktok.com/v2/auth/authorize/?{urllib.parse.urlencode(params)}"
    return redirect(auth_url)


@app.route('/tiktok/callback')
def tiktok_callback():
    code = request.args.get('code')
    state = request.args.get('state')
    error = request.args.get('error')
    
    if error:
        return f'<html><body style="font-family:Arial;padding:40px;text-align:center;background:#1a1a2e;color:white;"><h2 style="color:#ff6b6b;">Login Gagal</h2><p>{error}</p></body></html>'
    
    if state != session.get('tiktok_state'):
        return '<html><body style="font-family:Arial;padding:40px;text-align:center;background:#1a1a2e;color:white;"><h2 style="color:#ff6b6b;">Security Error</h2></body></html>'
    
    redirect_uri = TIKTOK_REDIRECT_URI or request.url_root.rstrip('/') + '/tiktok/callback'
    
    token_url = "https://open.tiktokapis.com/v2/oauth/token/"
    token_data = {
        'client_key': TIKTOK_CLIENT_KEY,
        'client_secret': TIKTOK_CLIENT_SECRET,
        'code': code,
        'grant_type': 'authorization_code',
        'redirect_uri': redirect_uri
    }
    
    try:
        response = requests.post(token_url, data=token_data)
        token_response = response.json()
        
        if 'access_token' in token_response:
            access_token = token_response['access_token']
            open_id = token_response.get('open_id', 'unknown')
            
            tokens_storage[open_id] = {
                'access_token': access_token,
                'refresh_token': token_response.get('refresh_token'),
            }
            
            return f'''
            <html>
            <head><title>Login Berhasil</title></head>
            <body style="font-family:Arial;padding:40px;text-align:center;background:#1a1a2e;color:white;">
                <h2 style="color:#4CAF50;">Login TikTok Berhasil!</h2>
                <p>Access Token:</p>
                <textarea style="width:80%;height:100px;background:#333;color:#0f0;padding:10px;" readonly>{access_token}</textarea>
                <p>Open ID: {open_id}</p>
                <script>
                    if (window.opener) {{
                        window.opener.postMessage({{type:'tiktok_auth_success',access_token:'{access_token}',open_id:'{open_id}'}},'*');
                        setTimeout(()=>window.close(),3000);
                    }}
                </script>
            </body>
            </html>
            '''
        else:
            error_msg = token_response.get('error_description', 'Unknown error')
            return f'<html><body style="font-family:Arial;padding:40px;text-align:center;background:#1a1a2e;color:white;"><h2 style="color:#ff6b6b;">Login Gagal</h2><p>{error_msg}</p></body></html>'
    except Exception as e:
        return f'<html><body style="font-family:Arial;padding:40px;text-align:center;background:#1a1a2e;color:white;"><h2 style="color:#ff6b6b;">Error</h2><p>{str(e)}</p></body></html>'


@app.route('/tos')
def tos():
    return '<html><head><meta name="tiktok-developers-site-verification" content="EZgif3TLZ43Yc1BopBqXJiiiB7pGO0xl"></head><body><h1>Terms of Service</h1><p>Video Quotes App TikTok OAuth Server</p></body></html>'


@app.route('/privacy')
def privacy():
    return '<html><head><meta name="tiktok-developers-site-verification" content="EZgif3TLZ43Yc1BopBqXJiiiB7pGO0xl"></head><body><h1>Privacy Policy</h1><p>We only collect TikTok tokens for authentication.</p></body></html>'


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
