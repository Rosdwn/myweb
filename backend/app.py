"""DataTutor 后端入口 — 注册 7 个 Blueprint + SocketIO"""
from flask import Flask, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO
from database import db
from dotenv import load_dotenv
import os

load_dotenv()

app = Flask(__name__, static_folder='../frontend', static_url_path='')
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///datatutor.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

CORS(app, supports_credentials=True)
db.init_app(app)
socketio = SocketIO(app, cors_allowed_origins='*')

# ===== 注册路由 =====
from routes.auth import auth_bp
from routes.courses import courses_bp
from routes.classes import classes_bp
from routes.progress import progress_bp
from routes.chat import chat_bp          # C
from routes.ai import ai_bp              # C
from routes.assessments import assessments_bp  # C

app.register_blueprint(auth_bp, url_prefix='/api/auth')
app.register_blueprint(courses_bp, url_prefix='/api/courses')
app.register_blueprint(classes_bp, url_prefix='/api/classes')
app.register_blueprint(progress_bp, url_prefix='/api/progress')
app.register_blueprint(chat_bp, url_prefix='/api/chat')
app.register_blueprint(ai_bp, url_prefix='/api/ai')
app.register_blueprint(assessments_bp, url_prefix='/api/assessments')

# ===== WebSocket 终端 =====
from terminal_ws.terminal import register_terminal_handlers
register_terminal_handlers(socketio)

# ===== 前台静态文件托管 =====
@app.route('/')
def index():
    return send_from_directory(app.static_folder, 'login.html')

@app.route('/<path:filename>')
def serve_static(filename):
    return send_from_directory(app.static_folder, filename)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    print('\n  DataTutor 启动成功！')
    print('  登录页: http://localhost:5000/login.html')
    print('  教师端: http://localhost:5000/teacher.html')
    print('  学生端: http://localhost:5000/hub.html\n')
    socketio.run(app, host='0.0.0.0', debug=False, port=5000, use_reloader=False)
