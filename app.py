from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import MySQLdb
import bcrypt
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = "1000564655"

# --- Configuración de conexión MySQL ---
DB_HOST = "localhost"
DB_USER = "root"
DB_PASS = ""
DB_NAME = "sensores"

def get_db_connection():
    return MySQLdb.connect(host=DB_HOST, user=DB_USER, passwd=DB_PASS, db=DB_NAME)

# --- Página inicial ---
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

# --- Registro de usuarios ---
@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if request.method == 'POST':
        nombre = request.form['nombre']
        email = request.form['email']
        password = request.form['password'].encode('utf-8')

        password_hash = bcrypt.hashpw(password, bcrypt.gensalt()).decode('utf-8')

        db = get_db_connection()
        cur = db.cursor()
        try:
            cur.execute("INSERT INTO usuarios (nombre, email, password_hash) VALUES (%s, %s, %s)",
                        (nombre, email, password_hash))
            db.commit()
            cur.close()
            db.close()
            return redirect(url_for('login'))
        except Exception as e:
            db.rollback()
            cur.close()
            db.close()
            return "Error al registrar: " + str(e)
    return render_template('registro.html')

# --- Login de usuario ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password'].encode('utf-8')

        db = get_db_connection()
        cur = db.cursor()
        cur.execute("SELECT id, password_hash FROM usuarios WHERE email = %s", (email,))
        user = cur.fetchone()
        cur.close()
        db.close()

        if user:
            user_id, pw_hash = user[0], user[1].encode('utf-8')
            if bcrypt.checkpw(password, pw_hash):
                session['user_id'] = user_id
                return redirect(url_for('dashboard'))
        return "Credenciales inválidas", 401
    return render_template('login.html')

# --- Logout ---
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# --- Dashboard protegido ---
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html')

# --- API: últimos 20 registros para dashboard ---
@app.route('/api/datos')
def api_datos():
    db = get_db_connection()
    cur = db.cursor()
    cur.execute("SELECT * FROM lecturas ORDER BY fecha DESC LIMIT 20")
    rows = cur.fetchall()
    cur.close()
    db.close()
    return jsonify([list(r) for r in rows])

# --- Página de análisis de datos ---
@app.route('/analisis')
def analisis():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('analisis.html')

# --- API: análisis con filtros de tiempo ---
@app.route('/api/analisis')
def api_analisis():
    rango = request.args.get('rango', '24h')
    db = get_db_connection()
    cur = db.cursor(MySQLdb.cursors.DictCursor)

    ahora = datetime.now()

    if rango == '24h':
        desde = ahora - timedelta(hours=24)
        cur.execute("SELECT * FROM lecturas WHERE fecha >= %s ORDER BY fecha ASC", (desde,))
    elif rango == '7d':
        desde = ahora - timedelta(days=7)
        cur.execute("SELECT * FROM lecturas WHERE fecha >= %s ORDER BY fecha ASC", (desde,))
    elif rango == '30d':
        desde = ahora - timedelta(days=30)
        cur.execute("SELECT * FROM lecturas WHERE fecha >= %s ORDER BY fecha ASC", (desde,))
    else:
        # Rango personalizado
        desde = request.args.get('desde')
        hasta = request.args.get('hasta')
        cur.execute("""
            SELECT * FROM lecturas 
            WHERE fecha BETWEEN %s AND %s 
            ORDER BY fecha ASC
        """, (desde, hasta))

    datos = cur.fetchall()
    cur.close()
    db.close()
    return jsonify(datos)

# --- ✅ Página principal de gráficos ---
@app.route('/graficos')
def graficos():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('graficos.html')

# --- ✅ Página de detalle por tipo de sensor ---
@app.route('/graficos/<tipo>')
def grafico_detalle(tipo):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    # Validación simple del parámetro
    allowed = ['temp_dht', 'temp_bmp', 'humedad', 'presion', 'luz']
    if tipo not in allowed:
        return "Tipo de gráfico no válido", 400
    return render_template('detalle.html', tipo=tipo)

# --- Ejecutar servidor ---
if __name__ == '__main__':
    app.run(debug=True)
