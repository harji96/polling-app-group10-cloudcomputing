from flask import Flask, request, jsonify, render_template_string, session, redirect, url_for
import sqlite3
import json
from datetime import datetime
import hashlib
import uuid

import html  # Add this to your imports

def escape_html(text):
    """Escape HTML to prevent XSS attacks"""
    if text is None:
        return ""
    return html.escape(str(text))

# Try to import boto3 for AWS services
try:
    import boto3
    AWS_AVAILABLE = True
except ImportError:
    print("boto3 not installed - AWS features disabled")
    AWS_AVAILABLE = False

app = Flask(__name__)
app.secret_key = 'polling-app-secret-2025'

# AWS Configuration
S3_BUCKET_URL = 'https://harsimransingh-c0942013.s3.amazonaws.com'
AWS_REGION = 'us-east-1'

# Initialize AWS services
if AWS_AVAILABLE:
    try:
        cloudwatch = boto3.client('cloudwatch', region_name=AWS_REGION)
        AWS_ENABLED = True
        print("✅ AWS CloudWatch initialized successfully")
    except Exception as e:
        print(f"⚠️ CloudWatch not available: {e}")
        AWS_ENABLED = False
else:
    AWS_ENABLED = False

# Enhanced HTML Templates with S3 Integration
LOGIN_TEMPLATE = f'''
<!DOCTYPE html>
<html>
<head>
    <title>Polling App - Login</title>
    <link rel="stylesheet" href="{S3_BUCKET_URL}/static/css/styles.css">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body>
    <div class="container">
        <h1>Enhanced Cloud Polling Application</h1>
        <p><small>🌩️ Powered by AWS S3 + EC2 + CloudWatch</small></p>
        <h3>Login</h3>
        {{{{ error_msg }}}}
        {{{{ success_msg }}}}
        <form method="POST">
            <input type="text" name="username" placeholder="Username" required>
            <input type="password" name="password" placeholder="Password" required>
            <button type="submit" class="btn-primary">Login</button>
        </form>
        <div class="link">
            <p>Don't have an account? <a href="/register">Register here</a></p>
        </div>
    </div>
    <script src="{S3_BUCKET_URL}/static/js/app.js"></script>
</body>
</html>
'''

REGISTER_TEMPLATE = f'''
<!DOCTYPE html>
<html>
<head>
    <title>Polling App - Register</title>
    <link rel="stylesheet" href="{S3_BUCKET_URL}/static/css/styles.css">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body>
    <div class="container">
        <h1>Enhanced Cloud Polling Application</h1>
        <p><small>🌩️ Powered by AWS S3 + EC2 + CloudWatch</small></p>
        <h3>Register</h3>
        {{{{ error_msg }}}}
        {{{{ success_msg }}}}
        <form method="POST">
            <input type="text" name="username" placeholder="Choose Username" required>
            <input type="password" name="password" placeholder="Choose Password" required>
            <input type="password" name="confirm_password" placeholder="Confirm Password" required>
            <button type="submit" class="btn-success">Register</button>
        </form>
        <div class="link">
            <p>Already have an account? <a href="/login">Login here</a></p>
        </div>
    </div>
    <script src="{S3_BUCKET_URL}/static/js/app.js"></script>
</body>
</html>
'''

CREATE_POLL_TEMPLATE = f'''
<!DOCTYPE html>
<html>
<head>
    <title>Create Poll - Polling App</title>
    <link rel="stylesheet" href="{S3_BUCKET_URL}/static/css/styles.css">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body>
    <div class="container">
        <div class="nav-back">
            <button class="btn-secondary" onclick="location.href='/dashboard'">← Back to Dashboard</button>
        </div>
        
        <h1>Create New Poll</h1>
        <p><small>🌩️ Assets served from AWS S3</small></p>
        {{{{ error_msg }}}}
        {{{{ success_msg }}}}
        
        <form method="POST" id="pollForm">
            <input type="text" name="question" placeholder="Poll Question" required>
            
            <div id="optionsContainer">
                <div class="option-input">
                    <input type="text" name="options" placeholder="Option 1" required>
                </div>
                <div class="option-input">
                    <input type="text" name="options" placeholder="Option 2" required>
                </div>
            </div>
            
            <button type="button" class="btn-info" onclick="addOption()">Add Option</button>
            <button type="submit" class="btn-success">Create Poll</button>
        </form>
    </div>
    
    <script src="{S3_BUCKET_URL}/static/js/app.js"></script>
</body>
</html>
'''

# CloudWatch Logging Functions
def log_metric(metric_name, value, unit='Count', namespace='PollingApp'):
    """Log metrics to CloudWatch"""
    if not AWS_ENABLED:
        print(f"📊 Metric: {namespace}/{metric_name} = {value} {unit}")
        return
    
    try:
        cloudwatch.put_metric_data(
            Namespace=namespace,
            MetricData=[
                {
                    'MetricName': metric_name,
                    'Value': value,
                    'Unit': unit,
                    'Timestamp': datetime.utcnow()
                },
            ]
        )
        print(f"✅ CloudWatch: {metric_name} = {value}")
    except Exception as e:
        print(f"❌ CloudWatch error: {e}")

def log_user_action(action, user_id=None):
    """Log user actions for analytics"""
    log_metric(f'UserAction_{action}', 1)
    if user_id:
        log_metric('ActiveUsers', 1, namespace='PollingApp/Users')

# Database functions
def init_db():
    """Initialize database with enhanced schema"""
    conn = sqlite3.connect('polling.db')
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Enhanced polls table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS polls (
            poll_id TEXT PRIMARY KEY,
            question TEXT NOT NULL,
            options TEXT NOT NULL,
            creator_id INTEGER NOT NULL,
            status TEXT DEFAULT 'OPEN',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (creator_id) REFERENCES users (user_id)
        )
    ''')
    
    # Enhanced votes table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS votes (
            vote_id TEXT PRIMARY KEY,
            poll_id TEXT NOT NULL,
            user_id INTEGER NOT NULL,
            option_index INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (poll_id) REFERENCES polls (poll_id),
            FOREIGN KEY (user_id) REFERENCES users (user_id),
            UNIQUE(poll_id, user_id)
        )
    ''')
    
    # Create indexes for better performance
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_polls_creator ON polls(creator_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_polls_status ON polls(status)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_votes_poll ON votes(poll_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_votes_user ON votes(user_id)')
    
    conn.commit()
    conn.close()
    print("✅ Database initialized with enhanced schema!")

# Helper functions
def hash_password(password):
    """Hash password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def check_password(password, hashed):
    """Check if password matches hash"""
    return hash_password(password) == hashed

def get_user_by_username(username):
    """Get user by username"""
    conn = sqlite3.connect('polling.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
    user = cursor.fetchone()
    conn.close()
    return user

def get_poll_data_for_dashboard():
    """Get polls data formatted for dashboard"""
    conn = sqlite3.connect('polling.db')
    cursor = conn.cursor()
    
    # Get open polls created by others with vote counts and user vote status
    cursor.execute('''
        SELECT p.poll_id, p.question, p.options, p.creator_id, p.status, p.created_at,
               CASE WHEN v.vote_id IS NOT NULL THEN 1 ELSE 0 END as user_voted,
               u.username as creator_name,
               (SELECT COUNT(*) FROM votes WHERE poll_id = p.poll_id) as vote_count
        FROM polls p
        JOIN users u ON p.creator_id = u.user_id
        LEFT JOIN votes v ON p.poll_id = v.poll_id AND v.user_id = ?
        WHERE p.status = 'OPEN' AND p.creator_id != ?
        ORDER BY p.created_at DESC
    ''', (session['user_id'], session['user_id']))
    open_polls = cursor.fetchall()
    
    # Get user's own polls with vote counts
    cursor.execute('''
        SELECT p.poll_id, p.question, p.options, p.creator_id, p.status, p.created_at,
               (SELECT COUNT(*) FROM votes WHERE poll_id = p.poll_id) as vote_count
        FROM polls p
        WHERE p.creator_id = ?
        ORDER BY p.created_at DESC
    ''', (session['user_id'],))
    my_polls = cursor.fetchall()
    
    conn.close()
    return open_polls, my_polls

# Test route
@app.route('/test-db')
def test_db():
    try:
        conn = sqlite3.connect('polling.db')
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM users')
        user_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM polls')
        poll_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM votes')
        vote_count = cursor.fetchone()[0]
        
        conn.close()
        
        # Log system health check
        log_metric('HealthCheck', 1)
        log_metric('DatabaseUsers', user_count, 'Count', 'PollingApp/Database')
        log_metric('DatabasePolls', poll_count, 'Count', 'PollingApp/Database')
        log_metric('DatabaseVotes', vote_count, 'Count', 'PollingApp/Database')
        
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>System Status - Polling App</title>
            <link rel="stylesheet" href="{S3_BUCKET_URL}/static/css/styles.css">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
        </head>
        <body>
            <div class="container">
                <h2>🔧 System Status Dashboard</h2>
                <p><small>Real-time metrics logged to AWS CloudWatch</small></p>
                
                <div class="stats">
                    <div class="stat">
                        <strong>{user_count}</strong>
                        Registered Users
                    </div>
                    <div class="stat">
                        <strong>{poll_count}</strong>
                        Total Polls
                    </div>
                    <div class="stat">
                        <strong>{vote_count}</strong>
                        Total Votes
                    </div>
                    <div class="stat">
                        <strong>{"✅" if AWS_ENABLED else "❌"}</strong>
                        CloudWatch
                    </div>
                </div>
                
                <div style="text-align: center; margin: 20px 0;">
                    <p style="color: #28a745; font-weight: bold; font-size: 18px;">
                        ✅ All Systems Operational
                    </p>
                    <p><small>Database: SQLite | Static Assets: AWS S3 | Monitoring: CloudWatch</small></p>
                </div>
                
                <div style="text-align: center; margin-top: 20px;">
                    <button class="btn-primary" onclick="location.href='/dashboard'">📊 Go to Dashboard</button>
                    <button class="btn-secondary" onclick="location.reload()">🔄 Refresh Status</button>
                </div>
            </div>
            <script src="{S3_BUCKET_URL}/static/js/app.js"></script>
        </body>
        </html>
        """
    except Exception as e:
        log_metric('DatabaseError', 1, 'Count', 'PollingApp/Errors')
        return f"❌ Database error: {e}"

# Authentication Routes
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        if not username or not password:
            error = '<div class="error">Please enter username and password</div>'
            success_msg = ''
            if request.args.get('registered'):
                success_msg = '<div class="success">Registration successful! Please login.</div>'
            
            return LOGIN_TEMPLATE.replace('{{ error_msg }}', error).replace('{{ success_msg }}', success_msg)
        
        user = get_user_by_username(username)
        if user and check_password(password, user[2]):  # user[2] is password_hash
            session['user_id'] = user[0]  # user[0] is user_id
            session['username'] = user[1]  # user[1] is username
            
            # Log successful login
            log_user_action('Login', user[0])
            log_metric('SuccessfulLogins', 1)
            
            return redirect(url_for('dashboard'))
        else:
            # Log failed login attempt
            log_metric('FailedLogins', 1)
            error = '<div class="error">Invalid username or password</div>'
            return LOGIN_TEMPLATE.replace('{{ error_msg }}', error).replace('{{ success_msg }}', '')
    
    # Handle GET request (when user first visits login page)
    success_msg = ''
    if request.args.get('registered'):
        success_msg = '<div class="success">Registration successful! Please login.</div>'
    
    return LOGIN_TEMPLATE.replace('{{ error_msg }}', '').replace('{{ success_msg }}', success_msg)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        # Validation
        if not username or not password:
            error = '<div class="error">Please fill in all fields</div>'
            return REGISTER_TEMPLATE.replace('{{ error_msg }}', error).replace('{{ success_msg }}', '')
        
        if password != confirm_password:
            error = '<div class="error">Passwords do not match</div>'
            return REGISTER_TEMPLATE.replace('{{ error_msg }}', error).replace('{{ success_msg }}', '')
        
        if len(password) < 4:
            error = '<div class="error">Password must be at least 4 characters</div>'
            return REGISTER_TEMPLATE.replace('{{ error_msg }}', error).replace('{{ success_msg }}', '')
        
        # Check if user exists
        if get_user_by_username(username):
            error = '<div class="error">Username already exists</div>'
            return REGISTER_TEMPLATE.replace('{{ error_msg }}', error).replace('{{ success_msg }}', '')
        
        # Create user
        try:
            conn = sqlite3.connect('polling.db')
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO users (username, password_hash) VALUES (?, ?)',
                (username, hash_password(password))
            )
            conn.commit()
            conn.close()
            
            # Log successful registration
            log_metric('UserRegistrations', 1)
            log_user_action('Register')
            
            return redirect(url_for('login') + '?registered=true')
        except Exception as e:
            log_metric('RegistrationErrors', 1)
            error = '<div class="error">Registration failed. Please try again.</div>'
            return REGISTER_TEMPLATE.replace('{{ error_msg }}', error).replace('{{ success_msg }}', '')
    
    return REGISTER_TEMPLATE.replace('{{ error_msg }}', '').replace('{{ success_msg }}', '')

# MAIN APPLICATION ROUTES
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    log_user_action('Dashboard_View', session['user_id'])
    
    open_polls, my_polls = get_poll_data_for_dashboard()
    
    # Build open polls HTML
    open_polls_html = ""
    if open_polls:
        for poll in open_polls:
            voted_class = "voted" if poll[6] > 0 else ""
            vote_button = f'<button class="btn-view" onclick="location.href=\'/poll/{poll[0]}\'">View Results</button>' if poll[6] > 0 else f'<button class="btn-vote" onclick="location.href=\'/poll/{poll[0]}\'">Vote Now</button>'
            voted_text = " | ✓ You voted" if poll[6] > 0 else ""
            
            open_polls_html += f'''
            <div class="poll-item {voted_class}">
                <h4>{escape_html(poll[1])}</h4>
                <div class="poll-meta">
                    Created by: {escape_html(poll[7])} | {poll[8]} votes total{voted_text}
                </div>
                <div class="poll-actions">
                    {vote_button}
                </div>
            </div>'''
    else:
        open_polls_html = '<div class="no-polls">No open polls available. Create one to get started!</div>'
    
    # Build my polls HTML
    my_polls_html = ""
    if my_polls:
        for poll in my_polls:
            status_class = poll[4].lower()
            close_button = f'<button class="btn-close" onclick="closePoll(\'{poll[0]}\')">Close Poll</button>' if poll[4] == 'OPEN' else ''
            
            my_polls_html += f'''
            <div class="poll-item">
                <h4>{escape_html(poll[1])}</h4>
                <div class="poll-meta">
                    Status: <span class="status-{status_class}">{poll[4]}</span> | 
                    {poll[6]} votes | Created: {poll[5][:10]}
                </div>
                <div class="poll-actions">
                    <button class="btn-view" onclick="location.href='/poll/{poll[0]}'">View Results</button>
                    {close_button}
                </div>
            </div>'''
    else:
        my_polls_html = '<div class="no-polls">You haven\'t created any polls yet.</div>'
    
    # Create the complete dashboard HTML
    dashboard_html = f'''
<!DOCTYPE html>
<html>
<head>
    <title>Enhanced Polling App - Dashboard</title>
    <link rel="stylesheet" href="{S3_BUCKET_URL}/static/css/styles.css">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body>
    <div class="header">
        <h1>Welcome, {session['username']}!</h1>
        <p>🌩️ Enhanced Cloud Computing Polling Application</p>
        <p><small>Architecture: AWS S3 (Static Assets) + EC2 (Application) + CloudWatch (Monitoring)</small></p>
        <div class="nav">
            <button class="btn-success" onclick="location.href='/create-poll'">✨ Create New Poll</button>
            <button class="btn-primary" onclick="location.href='/my-polls'">📊 My Polls</button>
            <button class="btn-secondary" onclick="location.href='/test-db'">🔧 System Status</button>
            <button class="btn-secondary" onclick="location.href='/logout'">🚪 Logout</button>
        </div>
    </div>
    
    <div class="section">
        <h2>🗳️ Open Polls - Vote Now!</h2>
        {open_polls_html}
    </div>
    
    <div class="section">
        <h2>📈 My Polls</h2>
        {my_polls_html}
    </div>
    
    <script src="{S3_BUCKET_URL}/static/js/app.js"></script>
<script>
// Close Poll Function
function closePoll(pollId) {{
    if (confirm('Are you sure you want to close this poll? This cannot be undone.')) {{
        fetch('/close-poll', {{
            method: 'POST',
            headers: {{'Content-Type': 'application/x-www-form-urlencoded'}},
            body: 'poll_id=' + pollId
        }}).then(response => response.json())
          .then(data => {{
              if (data.success) {{
                  alert('Poll closed successfully!');
                  location.reload();
              }} else {{
                  alert('Error: ' + data.message);
              }}
          }}).catch(error => {{
              alert('Network error: ' + error);
              console.error('Error:', error);
          }});
    }}
}}
</script>
</body>
</html>

'''
    
    return dashboard_html

@app.route('/create-poll', methods=['GET', 'POST'])
def create_poll():
    if 'user_id' not in session:
        return redirect(url_for('login'))
   
    if request.method == 'POST':
        # XSS Protection: Escape HTML in user inputs
        question = escape_html(request.form['question'].strip())
        options = [escape_html(opt.strip()) for opt in request.form.getlist('options') if opt.strip()]
       
        if len(options) < 2:
            error = '<div class="error">Please provide at least 2 options</div>'
            return CREATE_POLL_TEMPLATE.replace('{{ error_msg }}', error).replace('{{ success_msg }}', '')
       
        if len(options) > 6:
            error = '<div class="error">Maximum 6 options allowed</div>'
            return CREATE_POLL_TEMPLATE.replace('{{ error_msg }}', error).replace('{{ success_msg }}', '')
       
        try:
            poll_id = str(uuid.uuid4())
            options_json = json.dumps(options)
           
            conn = sqlite3.connect('polling.db')
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO polls (poll_id, question, options, creator_id) VALUES (?, ?, ?, ?)',
                (poll_id, question, options_json, session['user_id'])
            )
            conn.commit()
            conn.close()
           
            # Log poll creation
            log_metric('PollsCreated', 1)
            log_user_action('Poll_Created', session['user_id'])
            log_metric('PollOptions', len(options), 'Count', 'PollingApp/Analytics')
           
            return redirect(url_for('dashboard'))
        except Exception as e:
            log_metric('PollCreationErrors', 1)
            error = '<div class="error">Error creating poll. Please try again.</div>'
            return CREATE_POLL_TEMPLATE.replace('{{ error_msg }}', error).replace('{{ success_msg }}', '')
   
    return CREATE_POLL_TEMPLATE.replace('{{ error_msg }}', '').replace('{{ success_msg }}', '')


@app.route('/poll/<poll_id>')
def view_poll(poll_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    log_user_action('Poll_View', session['user_id'])
    
    conn = sqlite3.connect('polling.db')
    cursor = conn.cursor()
    
    # Get poll details
    cursor.execute('''
        SELECT p.*, u.username 
        FROM polls p 
        JOIN users u ON p.creator_id = u.user_id 
        WHERE p.poll_id = ?
    ''', (poll_id,))
    poll_data = cursor.fetchone()
    
    if not poll_data:
        conn.close()
        return redirect(url_for('dashboard'))
    
    poll = poll_data[:6]  # poll data
    creator_name = poll_data[6]  # creator username
    options = json.loads(poll[2])  # parse options JSON
    
    # Get vote counts for each option
    cursor.execute('SELECT option_index, COUNT(*) FROM votes WHERE poll_id = ? GROUP BY option_index', (poll_id,))
    vote_data = cursor.fetchall()
    vote_counts = [0] * len(options)
    for option_index, count in vote_data:
        if 0 <= option_index < len(vote_counts):
            vote_counts[option_index] = count
    
    # Check if user voted and get their choice
    cursor.execute('SELECT option_index FROM votes WHERE poll_id = ? AND user_id = ?', (poll_id, session['user_id']))
    user_vote = cursor.fetchone()
    user_voted = user_vote is not None
    user_voted_option = user_vote[0] if user_vote else None
    
    total_votes = sum(vote_counts)
    
    conn.close()
    
    # Build voting section HTML
    voting_html = ""
    if poll[4] == 'OPEN' and not user_voted:
        voting_html = f'''
        <div class="voting-section">
            <h3>🗳️ Cast Your Vote</h3>
            <form method="POST" action="/vote">
                <input type="hidden" name="poll_id" value="{poll[0]}">'''
        for i, option in enumerate(options):
            voting_html += f'''
                <div class="option">
                    <input type="radio" name="option_index" value="{i}" id="option{i}" required>
                    <label for="option{i}">{option}</label>
                </div>'''
        voting_html += '''
                <button type="submit" class="btn-success">Submit Vote</button>
            </form>
        </div>'''
    
    # Build results section HTML
    results_html = '<div class="results-section"><h3>📊 Results</h3>'
    if total_votes > 0:
        for i, option in enumerate(options):
            percentage = round(vote_counts[i] / total_votes * 100, 1) if total_votes > 0 else 0
            is_user_vote = user_voted_option == i
            font_weight = 'bold' if is_user_vote else 'normal'
            your_vote_text = ' ← Your Vote' if is_user_vote else ''
            
            results_html += f'''
            <div class="option-results">
                <div style="min-width: 200px; font-weight: {font_weight};">
                    {option}{your_vote_text}
                </div>
                <div class="progress-bar">
                    <div class="progress-fill" style="width: {percentage}%;">
                        {percentage}%
                    </div>
                </div>
                <div class="vote-count">{vote_counts[i]}</div>
            </div>'''
    else:
        results_html += '<p>No votes yet. Be the first to vote!</p>'
    results_html += '</div>'
    
    # Build close button HTML
    close_button = ""
    if poll[3] == session['user_id'] and poll[4] == 'OPEN':
        close_button = f'<button class="btn-danger" onclick="closePoll(\'{poll[0]}\')">Close Poll</button>'
    
    # Create complete poll view HTML
    poll_html = f'''
<!DOCTYPE html>
<html>
<head>
    <title>{poll[1]} - Polling App</title>
    <link rel="stylesheet" href="{S3_BUCKET_URL}/static/css/styles.css">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body>
    <div class="container">
        <button class="btn-secondary" onclick="location.href='/dashboard'">← Back to Dashboard</button>
        
        <h1>{poll[1]}</h1>
        
        <div class="poll-meta">
            <strong>Created by:</strong> {creator_name} | 
            <strong>Status:</strong> <span class="status-{poll[4].lower()}">{poll[4]}</span> | 
            <strong>Total Votes:</strong> {total_votes} | 
            <strong>Created:</strong> {poll[5][:19]}
        </div>
        
        {voting_html}
        
        {results_html}
        
        {close_button}
    </div>
    
    <script src="{S3_BUCKET_URL}/static/js/app.js"></script>
    <script>
// Close Poll Function
function closePoll(pollId) {{
    if (confirm('Are you sure you want to close this poll? This cannot be undone.')) {{
        fetch('/close-poll', {{
            method: 'POST',
            headers: {{'Content-Type': 'application/x-www-form-urlencoded'}},
            body: 'poll_id=' + pollId
        }}).then(response => response.json())
          .then(data => {{
              if (data.success) {{
                  alert('Poll closed successfully!');
                  location.reload();
              }} else {{
                  alert('Error: ' + data.message);
              }}
          }}).catch(error => {{
              alert('Network error: ' + error);
              console.error('Error:', error);
          }});
    }}
}}
</script>

</body>
</html>
'''
    
    return poll_html

@app.route('/vote', methods=['POST'])
def vote():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Safely get form data with defaults
    poll_id = request.form.get('poll_id')
    option_index = request.form.get('option_index')
    
    # Validate required data
    if not poll_id or not option_index:
        return redirect(url_for('dashboard'))
    
    try:
        option_index = int(option_index)
    except (ValueError, TypeError):
        return redirect(url_for('dashboard'))
    
    conn = sqlite3.connect('polling.db')
    cursor = conn.cursor()
    
    try:
        # Check if poll exists and is open
        cursor.execute('SELECT status FROM polls WHERE poll_id = ?', (poll_id,))
        poll = cursor.fetchone()
        if not poll or poll[0] != 'OPEN':
            conn.close()
            return redirect(url_for('view_poll', poll_id=poll_id))
        
        # Check if user already voted
        cursor.execute('SELECT vote_id FROM votes WHERE poll_id = ? AND user_id = ?', (poll_id, session['user_id']))
        if cursor.fetchone():
            conn.close()
            return redirect(url_for('view_poll', poll_id=poll_id))
        
        # Cast vote
        vote_id = str(uuid.uuid4())
        cursor.execute(
            'INSERT INTO votes (vote_id, poll_id, user_id, option_index) VALUES (?, ?, ?, ?)',
            (vote_id, poll_id, session['user_id'], option_index)
        )
        conn.commit()
        conn.close()
        
        # Log vote activity
        log_metric('VotesCast', 1)
        log_user_action('Vote_Cast', session['user_id'])
        log_metric('UserEngagement', 1, 'Count', 'PollingApp/Analytics')
        
        return redirect(url_for('view_poll', poll_id=poll_id))
    except Exception as e:
        conn.close()
        log_metric('VotingErrors', 1)
        print(f"Vote error: {e}")  # For debugging
        return redirect(url_for('view_poll', poll_id=poll_id))

@app.route('/close-poll', methods=['POST'])
def close_poll():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'})
    
    poll_id = request.form['poll_id']
    
    conn = sqlite3.connect('polling.db')
    cursor = conn.cursor()
    
    try:
        # Check if user owns the poll
        cursor.execute('SELECT creator_id, status FROM polls WHERE poll_id = ?', (poll_id,))
        poll = cursor.fetchone()
        
        if not poll:
            return jsonify({'success': False, 'message': 'Poll not found'})
        
        if poll[0] != session['user_id']:
            return jsonify({'success': False, 'message': 'You can only close your own polls'})
        
        if poll[1] != 'OPEN':
            return jsonify({'success': False, 'message': 'Poll is already closed'})
        
        # Close the poll
        cursor.execute('UPDATE polls SET status = ? WHERE poll_id = ?', ('CLOSED', poll_id))
        conn.commit()
        conn.close()
        
        # Log poll closure
        log_metric('PollsClosed', 1)
        log_user_action('Poll_Closed', session['user_id'])
        
        return jsonify({'success': True, 'message': 'Poll closed successfully'})
    except Exception as e:
        conn.close()
        log_metric('PollCloseErrors', 1)
        return jsonify({'success': False, 'message': 'Error closing poll'})

@app.route('/my-polls')
def my_polls():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    log_user_action('MyPolls_View', session['user_id'])
    
    conn = sqlite3.connect('polling.db')
    cursor = conn.cursor()
    
    # Get user's polls with vote counts
    cursor.execute('''
        SELECT p.poll_id, p.question, p.options, p.creator_id, p.status, p.created_at,
               (SELECT COUNT(*) FROM votes WHERE poll_id = p.poll_id) as vote_count
        FROM polls p
        WHERE p.creator_id = ?
        ORDER BY p.created_at DESC
    ''', (session['user_id'],))
    polls = cursor.fetchall()
    
    conn.close()
    
    # Build polls HTML
    polls_html = ""
    if polls:
        for poll in polls:
            status_class = poll[4].lower()
            close_button = f'<button class="btn-danger" onclick="closePoll(\'{poll[0]}\')">Close Poll</button>' if poll[4] == 'OPEN' else ''
            
            polls_html += f'''
            <div class="poll-item">
                <h3>{poll[1]}</h3>
                
                <div class="stats">
                    <div class="stat">
                        <strong>{poll[6]}</strong>
                        Total Votes
                    </div>
                    <div class="stat">
                        <span class="status-{status_class}">{poll[4]}</span>
                        Status
                    </div>
                    <div class="stat">
                        <strong>{poll[5][:10]}</strong>
                        Created
                    </div>
                </div>
                
                <div class="poll-actions">
                    <button class="btn-primary" onclick="location.href='/poll/{poll[0]}'">View Details</button>
                    {close_button}
                </div>
            </div>'''
    else:
        polls_html = '''
            <div class="no-polls">
                <h3>You haven't created any polls yet!</h3>
                <p>Start by creating your first poll.</p>
                <button class="btn-primary" onclick="location.href='/create-poll'">Create Poll</button>
            </div>'''
    
    # Create complete my polls HTML
    my_polls_html = f'''
<!DOCTYPE html>
<html>
<head>
    <title>My Polls - Enhanced Polling App</title>
    <link rel="stylesheet" href="{S3_BUCKET_URL}/static/css/styles.css">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body>
    <div class="container">
        <button class="btn-secondary" onclick="location.href='/dashboard'">← Back to Dashboard</button>
        
        <h1>📊 My Polls</h1>
        <p><small>🌩️ Real-time data with CloudWatch monitoring</small></p>
        
        {polls_html}
    </div>
    
    <script>
function closePoll(pollId) {{
    if (confirm('Are you sure you want to close this poll? This cannot be undone.')) {{
        fetch('/close-poll', {{
            method: 'POST',
            headers: {{'Content-Type': 'application/x-www-form-urlencoded'}},
            body: 'poll_id=' + pollId
        }}).then(response => response.json())
          .then(data => {{
              if (data.success) {{
                  alert('Poll closed successfully!');
                  location.reload();
              }} else {{
                  alert('Error: ' + data.message);
              }}
          }}).catch(error => {{
              alert('Network error: ' + error);
              console.error('Error:', error);
          }});
    }}
}}
</script>
</body>
</html>
'''
    
    return my_polls_html

@app.route('/logout')
def logout():
    if 'user_id' in session:
        log_user_action('Logout', session['user_id'])
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    print("🚀 Starting Enhanced Cloud Polling Application...")
    print(f"📁 Static assets: {S3_BUCKET_URL}")
    print(f"📊 CloudWatch: {'Enabled' if AWS_ENABLED else 'Disabled'}")
    print("=" * 50)
    
    init_db()
    app.run(host='0.0.0.0', port=80, debug=True)