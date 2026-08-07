// TaskFlow 공통 API 클라이언트
// 로컬(정적 서버로 프론트만 따로 띄운 경우)에서는 별도 포트의 uvicorn을 바라보고,
// 배포 환경(Vercel, 프론트+백엔드 동일 오리진)에서는 상대경로로 같은 도메인에 요청한다.
const _isLocalStatic = ["127.0.0.1", "localhost"].includes(location.hostname) && location.port === "5500";
window.API_BASE = window.API_BASE || (_isLocalStatic ? "http://127.0.0.1:8010" : "");

const TOKEN_KEY = "token";

window.Auth = {
  getToken: () => localStorage.getItem(TOKEN_KEY),
  setToken: (t) => localStorage.setItem(TOKEN_KEY, t),
  clearToken: () => localStorage.removeItem(TOKEN_KEY),
};

// 401(TOKEN_EXPIRED 포함) 수신 시 토큰을 지우고 로그인 화면으로 보낸다.
// 로그인 화면 자신에서는 리다이렉트 루프를 막기 위해 건너뛴다.
async function apiFetch(path, options = {}) {
  const token = window.Auth.getToken();
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (token) headers["Authorization"] = "Bearer " + token;

  let res;
  try {
    res = await fetch(window.API_BASE + path, { ...options, headers });
  } catch (networkErr) {
    throw { network: true, message: "서버에 연결할 수 없습니다" };
  }

  if (res.status === 401) {
    window.Auth.clearToken();
    if (!location.pathname.endsWith("login.html")) {
      location.href = "login.html";
    }
    throw { status: 401, code: "TOKEN_EXPIRED", message: "인증이 만료되었습니다" };
  }

  let body = null;
  const text = await res.text();
  if (text) {
    try { body = JSON.parse(text); } catch { body = null; }
  }

  if (!res.ok) {
    const err = body && body.error ? body.error : { code: "UNKNOWN", message: "요청 처리 중 오류가 발생했습니다" };
    throw { status: res.status, ...err };
  }
  return body;
}

window.Api = {
  signup: (email, password) => apiFetch("/auth/signup", { method: "POST", body: JSON.stringify({ email, password }) }),
  login: (email, password) => apiFetch("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  logout: () => apiFetch("/auth/logout", { method: "POST" }),
  me: () => apiFetch("/auth/me"),

  createTeam: (name) => apiFetch("/teams", { method: "POST", body: JSON.stringify({ name }) }),
  joinTeam: (invite_code) => apiFetch("/teams/join", { method: "POST", body: JSON.stringify({ invite_code }) }),
  getTeam: (teamId) => apiFetch(`/teams/${teamId}`),
  listMembers: (teamId) => apiFetch(`/teams/${teamId}/members`),
  leaveTeam: (teamId) => apiFetch(`/teams/${teamId}/leave`, { method: "DELETE" }),

  listTasks: (teamId, filter = "all") => apiFetch(`/teams/${teamId}/tasks?filter=${filter}`),
  createTask: (teamId, title, assignee_id) => apiFetch(`/teams/${teamId}/tasks`, { method: "POST", body: JSON.stringify({ title, assignee_id: assignee_id ?? null }) }),
  getTask: (taskId) => apiFetch(`/tasks/${taskId}`),
  updateTask: (taskId, title, assignee_id) => apiFetch(`/tasks/${taskId}`, { method: "PUT", body: JSON.stringify({ title, assignee_id: assignee_id ?? null }) }),
  updateTaskStatus: (taskId, status) => apiFetch(`/tasks/${taskId}/status`, { method: "PATCH", body: JSON.stringify({ status }) }),
  deleteTask: (taskId) => apiFetch(`/tasks/${taskId}`, { method: "DELETE" }),

  listMessages: (teamId, since) => apiFetch(`/teams/${teamId}/messages${since ? "?since=" + encodeURIComponent(since) : ""}`),
  sendMessage: (teamId, content) => apiFetch(`/teams/${teamId}/messages`, { method: "POST", body: JSON.stringify({ content }) }),
  deleteMessage: (messageId) => apiFetch(`/messages/${messageId}`, { method: "DELETE" }),
};

// ── 페이지 가드 ────────────────────────────────────────────
// 인증 필요 화면 진입 시 호출. 토큰 없으면 로그인으로, 있으면 /auth/me로 검증하고
// 팀 소속 여부에 따라 필요 시 리다이렉트한다.
window.requireAuth = async function ({ requireTeam = null } = {}) {
  if (!window.Auth.getToken()) {
    location.href = "login.html";
    return null;
  }
  let user;
  try {
    user = await window.Api.me();
  } catch (e) {
    return null; // apiFetch가 이미 login.html로 리다이렉트 처리함
  }

  if (requireTeam === true && user.team_id == null) {
    location.href = "team.html";
    return null;
  }
  if (requireTeam === false && user.team_id != null) {
    location.href = "kanban.html";
    return null;
  }
  return user;
};

window.ERROR_MESSAGES = {
  VALIDATION_ERROR: "입력 내용을 확인해주세요",
  EMAIL_TAKEN: "이미 가입된 이메일입니다",
  INVALID_CREDENTIALS: "이메일 또는 비밀번호가 일치하지 않습니다",
  TOKEN_EXPIRED: "인증이 만료되었습니다. 다시 로그인해주세요",
  FORBIDDEN: "권한이 없습니다",
  NOT_FOUND: "해당 항목을 찾을 수 없습니다",
  ALREADY_IN_TEAM: "이미 팀에 소속되어 있습니다",
  TOO_LONG: "메시지는 1000자 이내로 입력하세요",
  NOT_OWNER: "본인 메시지만 삭제할 수 있습니다",
};

window.errorMessage = (err) => (err && err.message) || window.ERROR_MESSAGES[err && err.code] || "오류가 발생했습니다";
