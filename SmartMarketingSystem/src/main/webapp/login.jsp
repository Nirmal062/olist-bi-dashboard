<%@ page language="java" contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%
    if (session.getAttribute("admin") != null) {
        response.sendRedirect(request.getContextPath() + "/dashboard.jsp"); return;
    }
    String errorMsg   = (String) request.getAttribute("errorMsg");
    String successMsg = (String) session.getAttribute("successMsg");
    if (successMsg != null) session.removeAttribute("successMsg");
    String msgParam   = request.getParameter("msg");
%>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8"/>
    <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
    <title>Login — Smart Marketing System</title>
    <link rel="stylesheet" href="<%= request.getContextPath() %>/css/style.css"/>
    <style>
        body { margin:0; font-family:'Segoe UI',system-ui,sans-serif; }
        .split-wrap { display:flex; min-height:100vh; }

        /* ── Left branding panel ── */
        .split-left {
            flex:1; background:linear-gradient(145deg,#1e1b4b 0%,#312e81 40%,#2563eb 100%);
            display:flex; flex-direction:column; justify-content:center;
            align-items:flex-start; padding:60px 50px; color:#fff;
        }
        .split-left .brand-logo { font-size:3rem; margin-bottom:12px; }
        .split-left h1 { font-size:2rem; font-weight:800; margin:0 0 8px; }
        .split-left .tagline { color:#a5b4fc; font-size:1rem; margin-bottom:40px; }
        .feature-list { list-style:none; padding:0; margin:0; }
        .feature-list li { display:flex; align-items:center; gap:12px;
                           margin-bottom:18px; font-size:.95rem; color:#c7d2fe; }
        .feature-list li .fi { font-size:1.4rem; }
        .split-left .footer-note { margin-top:auto; padding-top:40px;
                                   color:#6366f1; font-size:.78rem; }

        /* ── Right form panel ── */
        .split-right { width:480px; display:flex; align-items:center;
                       justify-content:center; background:#f8fafc; padding:40px 20px; }
        .form-card { background:#fff; border-radius:16px; padding:44px 40px;
                     width:100%; box-shadow:0 4px 24px rgba(0,0,0,.1); }
        .form-card h2 { font-size:1.5rem; font-weight:800; color:#1e293b; margin-bottom:4px; }
        .form-card .sub { color:#64748b; font-size:.85rem; margin-bottom:28px; }

        .pw-wrap { position:relative; }
        .pw-wrap input { padding-right:44px; }
        .pw-toggle { position:absolute; right:12px; top:50%; transform:translateY(-50%);
                     background:none; border:none; cursor:pointer; font-size:1.1rem; color:#94a3b8; }
        .btn-full { width:100%; justify-content:center; padding:12px; font-size:1rem; }
        .divider { text-align:center; color:#94a3b8; font-size:.82rem;
                   margin:20px 0; position:relative; }
        .divider::before, .divider::after { content:''; position:absolute;
            top:50%; width:40%; height:1px; background:#e2e8f0; }
        .divider::before { left:0; } .divider::after { right:0; }

        @media (max-width:800px) {
            .split-left { display:none; }
            .split-right { width:100%; }
        }
    </style>
</head>
<body>
<div class="split-wrap">

    <!-- ── Left Brand Panel ───────────────────────────────────────────── -->
    <div class="split-left">
        <div class="brand-logo">📊</div>
        <h1>Smart Marketing</h1>
        <p class="tagline">Your all-in-one marketing intelligence platform</p>

        <ul class="feature-list">
            <li><span class="fi">👥</span> Manage &amp; segment your customers</li>
            <li><span class="fi">📣</span> Create &amp; track campaign performance</li>
            <li><span class="fi">🔗</span> Log interactions &amp; measure conversions</li>
            <li><span class="fi">📈</span> Real-time analytics dashboard</li>
            <li><span class="fi">📄</span> Export PDF reports &amp; CSV data</li>
        </ul>

        <p class="footer-note">© 2024 Smart Marketing System · Powered by Jakarta EE + MySQL</p>
    </div>

    <!-- ── Right Form Panel ──────────────────────────────────────────── -->
    <div class="split-right">
        <div class="form-card">
            <h2>Welcome back 👋</h2>
            <p class="sub">Sign in to access your dashboard</p>

            <% if ("loggedout".equals(msgParam)) { %>
            <div class="alert alert-info">✅ You have been logged out successfully.</div>
            <% } %>
            <% if (successMsg != null) { %>
            <div class="alert alert-success">✅ <%= successMsg %></div>
            <% } %>
            <% if (errorMsg != null) { %>
            <div class="alert alert-error">⚠️ <%= errorMsg %></div>
            <% } %>

            <form action="${pageContext.request.contextPath}/LoginServlet" method="post"
                  onsubmit="return validateLogin()">
                <div class="form-group" style="margin-bottom:16px;">
                    <label for="username">Username</label>
                    <input type="text" id="username" name="username"
                           placeholder="Enter your username" required autofocus/>
                </div>
                <div class="form-group" style="margin-bottom:24px;">
                    <label for="password">Password</label>
                    <div class="pw-wrap">
                        <input type="password" id="password" name="password"
                               placeholder="Enter your password" required/>
                        <button type="button" class="pw-toggle" onclick="togglePw('password', this)">👁</button>
                    </div>
                </div>
                <button type="submit" class="btn btn-primary btn-full">🔐 Sign In</button>
            </form>

            <div class="divider">or</div>
            <div style="text-align:center;">
                <span style="font-size:.85rem;color:#64748b;">Don't have an account? </span>
                <a href="register.jsp"
                   style="color:#2563eb;font-weight:600;font-size:.85rem;">Create New Account</a>
            </div>

            <p style="text-align:center;color:#cbd5e1;font-size:.74rem;margin-top:24px;">
                Default: admin / admin123
            </p>
        </div>
    </div>
</div>

<script>
function togglePw(id, btn) {
    var el = document.getElementById(id);
    if (el.type === 'password') { el.type = 'text';     btn.textContent = '🙈'; }
    else                        { el.type = 'password'; btn.textContent = '👁'; }
}
function validateLogin() {
    var u = document.getElementById('username').value.trim();
    var p = document.getElementById('password').value.trim();
    if (!u || !p) { alert('Username and password are required.'); return false; }
    return true;
}
</script>
</body>
</html>
