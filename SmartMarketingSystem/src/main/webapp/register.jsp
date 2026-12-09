<%@ page language="java" contentType="text/html; charset=UTF-8" pageEncoding="UTF-8"
         import="com.smartmarketing.dao.AdminDAO,com.smartmarketing.util.ActivityFeed" %>
<%
    // Registration is public — do NOT redirect away even if a session exists.
    String errorMsg = (String) request.getAttribute("errorMsg");

    if ("POST".equalsIgnoreCase(request.getMethod())) {
        String username = request.getParameter("username") != null ? request.getParameter("username").trim() : "";
        String password = request.getParameter("password") != null ? request.getParameter("password").trim() : "";
        String confirm  = request.getParameter("confirm")  != null ? request.getParameter("confirm").trim()  : "";

        if (username.isEmpty() || password.isEmpty() || confirm.isEmpty()) {
            errorMsg = "All fields are required.";
        } else if (username.length() < 3) {
            errorMsg = "Username must be at least 3 characters.";
        } else if (password.length() < 6) {
            errorMsg = "Password must be at least 6 characters.";
        } else if (!password.equals(confirm)) {
            errorMsg = "Passwords do not match.";
        } else {
            AdminDAO adminDAO = new AdminDAO();
            if (adminDAO.usernameExists(username)) {
                errorMsg = "Username '" + username + "' is already taken. Choose another.";
            } else if (adminDAO.registerAdmin(username, password)) {
                ActivityFeed.log("🆕", "New admin '" + username + "' registered");
                session.setAttribute("successMsg", "Account created! Please log in.");
                response.sendRedirect(request.getContextPath() + "/login.jsp");
                return;
            } else {
                errorMsg = "Registration failed. Please try again.";
            }
        }
    }
%>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8"/>
    <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
    <title>Register — Smart Marketing System</title>
    <link rel="stylesheet" href="<%= request.getContextPath() %>/css/style.css"/>
    <style>
        body { margin:0; font-family:'Segoe UI',system-ui,sans-serif; }
        .split-wrap { display:flex; min-height:100vh; }
        .split-left {
            flex:1; background:linear-gradient(145deg,#1e1b4b 0%,#312e81 40%,#7c3aed 100%);
            display:flex; flex-direction:column; justify-content:center;
            align-items:flex-start; padding:60px 50px; color:#fff;
        }
        .split-left .brand-logo { font-size:3rem; margin-bottom:12px; }
        .split-left h1 { font-size:2rem; font-weight:800; margin:0 0 8px; }
        .split-left .tagline { color:#c4b5fd; font-size:1rem; margin-bottom:40px; }
        .req-list { list-style:none; padding:0; margin:0; }
        .req-list li { display:flex; align-items:center; gap:12px;
                       margin-bottom:14px; font-size:.9rem; color:#ddd6fe; }
        .req-list li .fi { font-size:1.2rem; }
        .split-left .footer-note { margin-top:auto; padding-top:40px;
                                   color:#8b5cf6; font-size:.78rem; }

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
        .strength-bar { height:4px; border-radius:2px; margin-top:6px;
                        background:#e2e8f0; transition:width .3s; }
        .strength-fill { height:100%; border-radius:2px; transition:all .3s; }

        @media (max-width:800px) {
            .split-left { display:none; }
            .split-right { width:100%; }
        }
    </style>
</head>
<body>
<div class="split-wrap">

    <!-- ── Left Brand Panel ── -->
    <div class="split-left">
        <div class="brand-logo">🔐</div>
        <h1>Create Account</h1>
        <p class="tagline">Join Smart Marketing as an Administrator</p>
        <ul class="req-list">
            <li><span class="fi">✅</span> Username: minimum 3 characters</li>
            <li><span class="fi">✅</span> Password: minimum 6 characters</li>
            <li><span class="fi">✅</span> Confirm password must match</li>
            <li><span class="fi">🔒</span> Password stored with SHA-256 encryption</li>
            <li><span class="fi">🚫</span> Duplicate usernames are not allowed</li>
        </ul>
        <p class="footer-note">© 2024 Smart Marketing System</p>
    </div>

    <!-- ── Right Form Panel ── -->
    <div class="split-right">
        <div class="form-card">
            <h2>New Admin Account</h2>
            <p class="sub">Fill in the details to register</p>

            <% if (errorMsg != null) { %>
            <div class="alert alert-error">⚠️ <%= errorMsg %></div>
            <% } %>

            <form action="${pageContext.request.contextPath}/register.jsp" method="post"
                  onsubmit="return validateRegister()">

                <div class="form-group" style="margin-bottom:16px;">
                    <label for="username">Username *</label>
                    <input type="text" id="username" name="username" minlength="3"
                           placeholder="Minimum 3 characters" required autofocus/>
                </div>

                <div class="form-group" style="margin-bottom:16px;">
                    <label for="password">Password *</label>
                    <div class="pw-wrap">
                        <input type="password" id="password" name="password" minlength="6"
                               placeholder="Minimum 6 characters" required
                               oninput="checkStrength(this.value)"/>
                        <button type="button" class="pw-toggle" onclick="togglePw('password',this)">👁</button>
                    </div>
                    <div class="strength-bar">
                        <div class="strength-fill" id="strengthFill" style="width:0%;background:#e2e8f0;"></div>
                    </div>
                    <small id="strengthLabel" style="color:#94a3b8;font-size:.75rem;"></small>
                </div>

                <div class="form-group" style="margin-bottom:24px;">
                    <label for="confirm">Confirm Password *</label>
                    <div class="pw-wrap">
                        <input type="password" id="confirm" name="confirm"
                               placeholder="Re-enter password" required/>
                        <button type="button" class="pw-toggle" onclick="togglePw('confirm',this)">👁</button>
                    </div>
                    <small id="matchLabel" style="font-size:.75rem;"></small>
                </div>

                <button type="submit" class="btn btn-primary btn-full">🚀 Create Account</button>
            </form>

            <div style="text-align:center;margin-top:20px;">
                <span style="font-size:.85rem;color:#64748b;">Already have an account? </span>
                <a href="<%= request.getContextPath() %>/login.jsp"
                   style="color:#2563eb;font-weight:600;font-size:.85rem;">Sign In</a>
            </div>
        </div>
    </div>
</div>

<script>
function togglePw(id, btn) {
    var el = document.getElementById(id);
    if (el.type === 'password') { el.type = 'text';     btn.textContent = '🙈'; }
    else                        { el.type = 'password'; btn.textContent = '👁'; }
}

function checkStrength(val) {
    var fill  = document.getElementById('strengthFill');
    var label = document.getElementById('strengthLabel');
    var score = 0;
    if (val.length >= 6)  score++;
    if (val.length >= 10) score++;
    if (/[A-Z]/.test(val)) score++;
    if (/[0-9]/.test(val)) score++;
    if (/[^A-Za-z0-9]/.test(val)) score++;
    var colors = ['#ef4444','#f97316','#eab308','#22c55e','#15803d'];
    var labels = ['Very Weak','Weak','Fair','Strong','Very Strong'];
    fill.style.width  = (score * 20) + '%';
    fill.style.background = colors[score - 1] || '#e2e8f0';
    label.textContent = score > 0 ? labels[score - 1] : '';
    label.style.color = colors[score - 1] || '#94a3b8';
}

document.getElementById('confirm').addEventListener('input', function() {
    var pw = document.getElementById('password').value;
    var ml = document.getElementById('matchLabel');
    if (this.value === '') { ml.textContent = ''; return; }
    if (this.value === pw) { ml.textContent = '✅ Passwords match';    ml.style.color='#16a34a'; }
    else                   { ml.textContent = '❌ Passwords do not match'; ml.style.color='#dc2626'; }
});

function validateRegister() {
    var u  = document.getElementById('username').value.trim();
    var p  = document.getElementById('password').value;
    var c  = document.getElementById('confirm').value;
    if (!u || !p || !c)       { alert('All fields are required.'); return false; }
    if (u.length < 3)         { alert('Username must be at least 3 characters.'); return false; }
    if (p.length < 6)         { alert('Password must be at least 6 characters.'); return false; }
    if (p !== c)              { alert('Passwords do not match.'); return false; }
    return true;
}
</script>
</body>
</html>

