/**
 * DataTutor 前端 API 封装层 v2.0
 * 严格对齐 三人分工文档 + 开发文档 中的 API 契约
 * 供角色 B（前端页面）和角色 C（teacher.html）共用
 */

const API_BASE = '/api';

// ============================================================
// Token 管理
// ============================================================
function getToken() {
  return localStorage.getItem('datatutor_token');
}

// ============================================================
// 通用请求封装 —— 401 自动跳转登录页
// ============================================================
async function apiFetch(url, options) {
  options = options || {};
  var token = getToken();
  var headers = { 'Content-Type': 'application/json' };
  if (options.headers) Object.assign(headers, options.headers);
  if (token) headers['Authorization'] = 'Bearer ' + token;
  var res = await fetch(API_BASE + url, Object.assign({}, options, { headers: headers }));
  if (res.status === 401) {
    localStorage.removeItem('datatutor_token');
    localStorage.removeItem('datatutor_user');
    window.location.href = 'login.html';
    throw new Error('未授权');
  }
  // 处理 204 No Content 等空响应体
  if (res.status === 204 || res.headers.get('content-length') === '0') {
    if (!res.ok) throw new Error('请求失败');
    return {};
  }
  var text = await res.text();
  var data;
  try { data = JSON.parse(text); } catch(e) { data = { _raw: text }; }
  if (!res.ok) throw new Error(data.error || data.message || '请求失败 (' + res.status + ')');
  return data;
}

// ============================================================
// API 命名空间 —— 严格按契约方法签名
// ============================================================
var API = {
  // ---- 登录 ----
  login: function(username, password, role) {
    return apiFetch('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username: username, password: password, role: role })
    });
  },

  // ---- 注册 ----
  register: function(username, password, displayName, role) {
    return apiFetch('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ username: username, password: password, display_name: displayName, role: role })
    });
  },

  // ---- 登出 ----
  logout: function() {
    localStorage.removeItem('datatutor_token');
    localStorage.removeItem('datatutor_user');
    window.location.href = 'login.html';
  },

  // ---- 当前用户 ----
  getCurrentUser: function() {
    var raw = localStorage.getItem('datatutor_user');
    if (!raw) return null;
    try { return JSON.parse(raw); } catch(e) { return null; }
  },

  // ---- 课程 ----
  getCourses: function(role) {
    return apiFetch('/courses?role=' + (role || 'student'));
  },

  getCourseDetail: function(id) {
    return apiFetch('/courses/' + id);
  },

  createCourse: function(name, desc, isPublic) {
    return apiFetch('/courses', {
      method: 'POST',
      body: JSON.stringify({ name: name, description: desc, is_public: isPublic || false })
    });
  },

  updateCourse: function(id, name, desc) {
    return apiFetch('/courses/' + id, {
      method: 'PUT',
      body: JSON.stringify({ name: name, description: desc })
    });
  },

  deleteCourse: function(id) {
    return apiFetch('/courses/' + id, { method: 'DELETE' });
  },

  // ---- 子任务 ----
  getSubtasks: function(courseId) {
    return apiFetch('/courses/' + courseId + '/subtasks');
  },

  saveSubtasks: function(courseId, subtasks) {
    return apiFetch('/courses/' + courseId + '/subtasks', {
      method: 'POST',
      body: JSON.stringify({ subtasks: subtasks })
    });
  },

  // ---- 班级 ----
  getClassesByCourse: function(courseId) {
    return apiFetch('/classes/course/' + courseId);
  },

  createClass: function(courseId, name) {
    return apiFetch('/classes/create', {
      method: 'POST',
      body: JSON.stringify({ course_id: courseId, name: name })
    });
  },

  joinClass: function(classCode, teacherName) {
    return apiFetch('/classes/join', {
      method: 'POST',
      body: JSON.stringify({ class_code: classCode, teacher_name: teacherName || '' })
    });
  },

  getClassProgress: function(classId) {
    return apiFetch('/classes/' + classId + '/progress');
  },

  // ---- 进度 ----
  getProgress: function(courseId) {
    return apiFetch('/progress/' + courseId);
  },

  startSubtask: function(subtaskId) {
    return apiFetch('/progress/start', {
      method: 'POST',
      body: JSON.stringify({ subtask_id: subtaskId })
    });
  },

  completeSubtask: function(subtaskId) {
    return apiFetch('/progress/complete', {
      method: 'POST',
      body: JSON.stringify({ subtask_id: subtaskId })
    });
  },

  getTrainingTime: function() {
    return apiFetch('/progress/training_time');
  },

  // ---- 对话历史 ----
  getChatHistory: function(subtaskId) {
    return apiFetch('/chat/history/' + subtaskId);
  },

  saveChatMessage: function(subtaskId, role, content) {
    return apiFetch('/chat/save', {
      method: 'POST',
      body: JSON.stringify({ subtask_id: subtaskId, role: role, content: content })
    });
  },

  // ---- 知识面板对话 ----
  getKnowledgeChats: function(subtaskId) {
    return apiFetch('/chat/knowledge/' + subtaskId);
  },

  saveKnowledgeChat: function(subtaskId, role, content) {
    return apiFetch('/chat/knowledge/save', {
      method: 'POST',
      body: JSON.stringify({ subtask_id: subtaskId, role: role, content: content })
    });
  },

  // ---- AI 代理 ----
  aiChat: function(messages) {
    return apiFetch('/ai/chat', {
      method: 'POST',
      body: JSON.stringify({ messages: messages })
    });
  },

  aiKnowledge: function(messages) {
    return apiFetch('/ai/knowledge', {
      method: 'POST',
      body: JSON.stringify({ messages: messages })
    });
  },

  // ---- 实训报告 ----
  getAssessment: function(studentId, courseId) {
    return apiFetch('/assessments/' + studentId + '/' + courseId);
  }
};
