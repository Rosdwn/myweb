"""班级路由 — 完整实现"""
from flask import Blueprint, request, jsonify
from database import db
from models import Course, CourseClass, ClassStudent, TaskProgress, Subtask, User
from routes.auth import token_required, teacher_required
import random
import string

classes_bp = Blueprint('classes', __name__)


def _gen_class_code():
    """生成 6 位班级码"""
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))


@classes_bp.route('/create', methods=['POST'])
@teacher_required
def create_class(current_user):
    """创建班级"""
    data = request.get_json()
    course_id = data.get('course_id')
    course = Course.query.get_or_404(course_id)
    if course.teacher_id != current_user.id:
        return jsonify({'error': '无权操作'}), 403

    code = _gen_class_code()
    cls = CourseClass(
        course_id=course_id,
        teacher_id=current_user.id,
        name=data['name'],
        class_code=code,
    )
    db.session.add(cls)
    db.session.commit()
    return jsonify({'id': cls.id, 'class_code': code, 'message': '班级创建成功'}), 201


@classes_bp.route('/course/<int:course_id>', methods=['GET'])
@token_required
def get_classes(current_user, course_id):
    """获取课程下的班级列表"""
    classes = CourseClass.query.filter_by(course_id=course_id).all()
    result = []
    for c in classes:
        result.append({
            'id': c.id,
            'name': c.name,
            'class_code': c.class_code,
            'student_count': len(c.students) if c.students else 0,
        })
    return jsonify(result)


@classes_bp.route('/join', methods=['POST'])
@token_required
def join_class(current_user):
    """学生通过班级码加入班级"""
    data = request.get_json()
    cls = CourseClass.query.filter_by(class_code=data['class_code']).first()
    if not cls:
        return jsonify({'error': '班级码无效'}), 404

    existing = ClassStudent.query.filter_by(
        class_id=cls.id, student_id=current_user.id
    ).first()
    if existing:
        return jsonify({'error': '已加入该班级'}), 400

    cs = ClassStudent(class_id=cls.id, student_id=current_user.id)
    db.session.add(cs)
    db.session.commit()
    return jsonify({'message': '加入班级成功', 'course_id': cls.course_id})


@classes_bp.route('/<int:class_id>/progress', methods=['GET'])
@token_required
def get_class_progress(current_user, class_id):
    """获取班级学生进度（教师查看）"""
    cls = CourseClass.query.get_or_404(class_id)
    subtasks = Subtask.query.filter_by(course_id=cls.course_id).order_by(Subtask.order_index).all()
    total = len(subtasks)

    students = []
    for cs in cls.students:
        student = User.query.get(cs.student_id)
        if not student:
            continue
        completed = TaskProgress.query.filter(
            TaskProgress.student_id == student.id,
            TaskProgress.subtask_id.in_([s.id for s in subtasks]),
            TaskProgress.status == 'completed'
        ).count()

        status = '已完成' if completed == total else ('进行中' if completed > 0 else '未开始')
        students.append({
            'student_id': student.id,
            'name': student.display_name or student.username,
            'progress': completed,
            'total': total,
            'status': status,
        })

    # Sort: completed first, then by progress desc
    students.sort(key=lambda x: (-x['progress'], x['name']))
    return jsonify({'students': students})
