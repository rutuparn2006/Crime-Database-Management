from flask import Flask, request, jsonify
from flask_cors import CORS
import pg8000
import hashlib
import re
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = os.urandom(24)
CORS(app, supports_credentials=True)

def get_db_connection():
    password = os.environ.get("DB_PASSWORD")
    if not password:
        raise RuntimeError("The DB_PASSWORD environment variable is required.")
    return pg8000.connect(
        host="localhost",
        database="crime_db",
        user="postgres",
        password=password
    )

# ========== USER AUTHENTICATION ENDPOINTS ==========

@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    print(f"📝 Registration attempt: {data.get('username')}")
    
    if not data.get('username') or len(data['username']) < 3:
        return jsonify({'success': False, 'message': 'Username must be at least 3 characters'})
    
    if not data.get('email') or not re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', data['email']):
        return jsonify({'success': False, 'message': 'Valid email is required'})
    
    if not data.get('password') or len(data['password']) < 6:
        return jsonify({'success': False, 'message': 'Password must be at least 6 characters'})
    
    if data['password'] != data.get('confirm_password'):
        return jsonify({'success': False, 'message': 'Passwords do not match'})
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT COUNT(*) FROM users WHERE username = %s", (data['username'],))
        if cursor.fetchone()[0] > 0:
            return jsonify({'success': False, 'message': 'Username already exists'})
        
        cursor.execute("SELECT COUNT(*) FROM users WHERE email = %s", (data['email'],))
        if cursor.fetchone()[0] > 0:
            return jsonify({'success': False, 'message': 'Email already registered'})
        
        password_hash = hashlib.sha256(data['password'].encode()).hexdigest()
        cursor.execute("""
            INSERT INTO users (username, email, password_hash, full_name, role, created_at)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING user_id
        """, (data['username'], data['email'], password_hash, data.get('full_name', ''), 'officer', datetime.now()))
        user_id = cursor.fetchone()[0]
        conn.commit()
        
        print(f"✅ User registered: {data['username']}")
        return jsonify({'success': True, 'message': 'Registration successful! Please login.'})
    except Exception as e:
        print(f"❌ Registration error: {e}")
        return jsonify({'success': False, 'message': str(e)})
    finally:
        cursor.close()
        conn.close()

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    
    if not data.get('username') or not data.get('password'):
        return jsonify({'success': False, 'message': 'Username and password required'})
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        password_hash = hashlib.sha256(data['password'].encode()).hexdigest()
        cursor.execute("""
            SELECT user_id, username, full_name, role FROM users 
            WHERE username = %s AND password_hash = %s
        """, (data['username'], password_hash))
        
        user = cursor.fetchone()
        
        if user:
            cursor.execute("UPDATE users SET last_login = %s WHERE user_id = %s", (datetime.now(), user[0]))
            conn.commit()
            print(f"✅ User logged in: {user[1]}")
            return jsonify({
                'success': True, 
                'message': 'Login successful!',
                'user': {'id': user[0], 'username': user[1], 'full_name': user[2], 'role': user[3]}
            })
        else:
            return jsonify({'success': False, 'message': 'Invalid username or password'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})
    finally:
        cursor.close()
        conn.close()

# ========== CRIME RECORD ENDPOINTS ==========

@app.route('/api/stats', methods=['GET'])
def get_stats():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM fir")
    total_firs = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM criminals")
    total_criminals = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM fir WHERE status != 'Closed'")
    open_cases = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM crimes WHERE severity IN ('High', 'Critical')")
    high_severity = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM officers")
    total_officers = cursor.fetchone()[0]
    cursor.close()
    conn.close()
    return jsonify({
        'total_firs': total_firs,
        'total_criminals': total_criminals,
        'open_cases': open_cases,
        'high_severity': high_severity,
        'total_officers': total_officers
    })

@app.route('/api/firs', methods=['GET'])
def get_firs():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT f.fir_id, f.fir_number, c.name, o.name, cr.crime_type, f.incident_date, f.status
        FROM fir f
        JOIN criminals c ON f.criminal_id = c.criminal_id
        JOIN officers o ON f.officer_id = o.officer_id
        JOIN crimes cr ON f.crime_id = cr.crime_id
        ORDER BY f.fir_id DESC
    """)
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify([{
        'fir_id': r[0], 'fir_number': r[1], 'criminal_name': r[2],
        'officer_name': r[3], 'crime_type': r[4], 'incident_date': str(r[5]), 'status': r[6]
    } for r in results])

@app.route('/api/criminals', methods=['GET'])
def get_criminals():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT criminal_id, name, date_of_birth, address, prior_crimes FROM criminals ORDER BY criminal_id DESC")
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify([{
        'criminal_id': r[0], 'name': r[1], 'date_of_birth': str(r[2]) if r[2] else None,
        'address': r[3], 'prior_crimes': r[4]
    } for r in results])

@app.route('/api/officers', methods=['GET'])
def get_officers():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT officer_id, name, rank, station, badge_number FROM officers")
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify([{
        'officer_id': r[0], 'name': r[1], 'rank': r[2], 'station': r[3], 'badge_number': r[4]
    } for r in results])

@app.route('/api/crimes', methods=['GET'])
def get_crimes():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT crime_id, crime_type, severity FROM crimes")
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify([{'crime_id': r[0], 'crime_type': r[1], 'severity': r[2]} for r in results])

@app.route('/api/courts', methods=['GET'])
def get_courts():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT court_id, court_name, location FROM courts")
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify([{'court_id': r[0], 'court_name': r[1], 'location': r[2]} for r in results])

@app.route('/api/fir', methods=['POST'])
def add_fir():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT COUNT(*) FROM fir WHERE fir_number = %s", (data['fir_number'],))
        if cursor.fetchone()[0] > 0:
            return jsonify({'success': False, 'message': 'FIR number already exists!'})
        
        cursor.execute("""
            INSERT INTO fir (fir_number, criminal_id, officer_id, crime_id, court_id, incident_date, incident_location, complaint_text, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'Active')
            RETURNING fir_id
        """, (data['fir_number'], data['criminal_id'], data['officer_id'], data.get('crime_id'),
              data.get('court_id'), data['incident_date'], data['incident_location'], data['complaint_text']))
        new_id = cursor.fetchone()[0]
        conn.commit()
        return jsonify({'success': True, 'message': 'FIR filed successfully!', 'fir_id': new_id})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})
    finally:
        cursor.close()
        conn.close()

@app.route('/api/criminal', methods=['POST'])
def add_criminal():
    data = request.json
    if not data.get('name'):
        return jsonify({'success': False, 'message': 'Name is required'})
    
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO criminals (name, date_of_birth, address, crime_history, prior_crimes)
            VALUES (%s, %s, %s, %s, 0)
            RETURNING criminal_id
        """, (data['name'], data.get('date_of_birth'), data.get('address', ''), data.get('crime_history', '')))
        new_id = cursor.fetchone()[0]
        conn.commit()
        return jsonify({'success': True, 'message': 'Criminal added!', 'criminal_id': new_id})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})
    finally:
        cursor.close()
        conn.close()

@app.route('/api/officer', methods=['POST'])
def add_officer():
    data = request.json
    if not data.get('name') or not data.get('badge_number'):
        return jsonify({'success': False, 'message': 'Name and badge number required'})
    
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT COUNT(*) FROM officers WHERE badge_number = %s", (data['badge_number'],))
        if cursor.fetchone()[0] > 0:
            return jsonify({'success': False, 'message': 'Badge number already exists!'})
        
        cursor.execute("""
            INSERT INTO officers (name, rank, station, badge_number)
            VALUES (%s, %s, %s, %s)
            RETURNING officer_id
        """, (data['name'], data.get('rank', 'Constable'), data.get('station', ''), data['badge_number']))
        new_id = cursor.fetchone()[0]
        conn.commit()
        return jsonify({'success': True, 'message': 'Officer added!', 'officer_id': new_id})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})
    finally:
        cursor.close()
        conn.close()

@app.route('/api/search', methods=['GET'])
def search_criminal():
    search_term = request.args.get('q', '')
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT criminal_id, name, date_of_birth, address, prior_crimes 
        FROM criminals WHERE name ILIKE %s
    """, (f'%{search_term}%',))
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify([{
        'criminal_id': r[0], 'name': r[1], 'date_of_birth': str(r[2]) if r[2] else None,
        'address': r[3], 'prior_crimes': r[4]
    } for r in results])

@app.route('/api/status/<int:fir_id>', methods=['PUT'])
def update_status(fir_id):
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE fir SET status = %s WHERE fir_id = %s", (data['status'], fir_id))
        cursor.execute("""
            INSERT INTO case_status (fir_id, status, remarks, updated_by)
            VALUES (%s, %s, %s, %s)
        """, (fir_id, data['status'], data.get('remarks', ''), data.get('updated_by', 'System')))
        conn.commit()
        return jsonify({'success': True, 'message': 'Status updated!'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})
    finally:
        cursor.close()
        conn.close()

@app.route('/api/health', methods=['GET'])
def health_check():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        cursor.close()
        conn.close()
        return jsonify({'status': 'healthy', 'database': 'connected'})
    except Exception as e:
        return jsonify({'status': 'unhealthy', 'database': 'disconnected', 'error': str(e)}), 500

if __name__ == '__main__':
    print("=" * 60)
    print("🛡️ CRIME RECORD MANAGEMENT SYSTEM - WITH USER AUTH")
    print("=" * 60)
    print("🌐 Server running on: http://localhost:5000")
    print("📝 Endpoints:")
    print("   POST /api/register - Create account")
    print("   POST /api/login - Login")
    print("   GET  /api/stats - Dashboard stats")
    print("   GET  /api/firs - All FIRs")
    print("   GET  /api/criminals - All criminals")
    print("   GET  /api/officers - All officers")
    print("   POST /api/fir - File FIR")
    print("   POST /api/criminal - Add criminal")
    print("   POST /api/officer - Add officer")
    print("=" * 60)
    app.run(debug=True, port=5000)