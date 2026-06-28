"""课程路由 — 完整实现"""
from flask import Blueprint, request, jsonify
from database import db
from models import Course, Subtask
from routes.auth import token_required, teacher_required
import json

courses_bp = Blueprint('courses', __name__)


@courses_bp.route('', methods=['GET'])
@token_required
def list_courses(current_user):
    """获取课程列表：教师只看自己的，学生看公开+自己班级的"""
    if current_user.role == 'teacher':
        courses = Course.query.filter_by(teacher_id=current_user.id).all()
    else:
        courses = Course.query.filter_by(is_public=True).all()

    return jsonify([{
        'id': c.id,
        'name': c.name,
        'description': c.description,
        'is_public': c.is_public,
        'teacher_id': c.teacher_id,
        'subtask_count': len(c.subtasks) if c.subtasks else 0,
    } for c in courses])


@courses_bp.route('/<int:course_id>', methods=['GET'])
@token_required
def get_course(current_user, course_id):
    """获取课程详情"""
    course = Course.query.get_or_404(course_id)
    return jsonify({
        'id': course.id,
        'name': course.name,
        'description': course.description,
        'is_public': course.is_public,
        'teacher_id': course.teacher_id,
    })


@courses_bp.route('', methods=['POST'])
@teacher_required
def create_course(current_user):
    """创建课程"""
    data = request.get_json()
    course = Course(
        teacher_id=current_user.id,
        name=data['name'],
        description=data.get('description', ''),
        is_public=data.get('is_public', False),
    )
    db.session.add(course)
    db.session.commit()
    return jsonify({'id': course.id, 'message': '课程创建成功'}), 201


@courses_bp.route('/<int:course_id>', methods=['PUT'])
@teacher_required
def update_course(current_user, course_id):
    """编辑课程"""
    course = Course.query.get_or_404(course_id)
    if course.teacher_id != current_user.id:
        return jsonify({'error': '无权操作'}), 403
    data = request.get_json()
    course.name = data.get('name', course.name)
    course.description = data.get('description', course.description)
    if 'is_public' in data:
        course.is_public = data['is_public']
    db.session.commit()
    return jsonify({'message': '课程已更新'})


@courses_bp.route('/<int:course_id>', methods=['DELETE'])
@teacher_required
def delete_course(current_user, course_id):
    """删除课程"""
    course = Course.query.get_or_404(course_id)
    if course.teacher_id != current_user.id:
        return jsonify({'error': '无权操作'}), 403
    db.session.delete(course)
    db.session.commit()
    return jsonify({'message': '课程已删除'})


@courses_bp.route('/<int:course_id>/subtasks', methods=['GET'])
@token_required
def get_subtasks(current_user, course_id):
    """获取课程的子任务列表"""
    course = Course.query.get_or_404(course_id)
    return jsonify({
        'subtasks': [{
            'id': s.id,
            'name': s.name,
            'command': s.command,
            'expected_output': s.expected_output,
            'knowledge_text': s.knowledge_text,
            'order_index': s.order_index,
        } for s in sorted(course.subtasks, key=lambda x: x.order_index)]
    })


@courses_bp.route('/<int:course_id>/subtasks', methods=['POST'])
@teacher_required
def save_subtasks(current_user, course_id):
    """批量保存子任务（替换当前课程所有子任务）"""
    course = Course.query.get_or_404(course_id)
    if course.teacher_id != current_user.id:
        return jsonify({'error': '无权操作'}), 403
    data = request.get_json()
    subtask_list = data.get('subtasks', [])

    # 删除旧子任务
    Subtask.query.filter_by(course_id=course_id).delete()

    # 插入新子任务
    for i, st in enumerate(subtask_list):
        s = Subtask(
            course_id=course_id,
            order_index=i,
            name=st.get('name', ''),
            command=st.get('command', ''),
            expected_output=st.get('expected_output', ''),
            knowledge_text=st.get('knowledge_text', ''),
        )
        db.session.add(s)
    db.session.commit()
    return jsonify({'message': f'已保存 {len(subtask_list)} 个子任务'})
