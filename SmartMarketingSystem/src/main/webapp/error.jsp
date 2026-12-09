<%@ page language="java" contentType="text/html; charset=UTF-8" pageEncoding="UTF-8"
         isErrorPage="true" %>
<%
    Integer statusCode  = (Integer)   request.getAttribute("jakarta.servlet.error.status_code");
    String  errorMsg    = (String)    request.getAttribute("jakarta.servlet.error.message");
    String  requestUri  = (String)    request.getAttribute("jakarta.servlet.error.request_uri");
    Throwable throwable = (Throwable) request.getAttribute("jakarta.servlet.error.exception");

    if (statusCode == null) statusCode = 500;
    if (errorMsg   == null || errorMsg.isEmpty()) errorMsg = "An unexpected error occurred.";

    // Log to console
    System.err.println("[SmartMarketing] HTTP " + statusCode + " on " + requestUri + " — " + errorMsg);
    if (throwable != null) throwable.printStackTrace();
%>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8"/>
    <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
    <title>Error <%= statusCode %> — Smart Marketing System</title>
    <link rel="stylesheet" href="<%= request.getContextPath() %>/css/style.css"/>
    <style>
        .error-wrap { min-height:100vh; display:flex; align-items:center; justify-content:center;
                      background:linear-gradient(135deg,#1e293b 0%,#2563eb 100%); }
        .error-box  { background:#fff; border-radius:16px; padding:50px 44px; max-width:500px;
                      width:100%; text-align:center; box-shadow:0 20px 60px rgba(0,0,0,.25); }
        .error-code { font-size:5rem; font-weight:900; color:#2563eb; line-height:1; }
        .error-title{ font-size:1.4rem; font-weight:700; color:#1e293b; margin:12px 0 8px; }
        .error-desc { color:#64748b; font-size:.92rem; margin-bottom:28px; }
    </style>
</head>
<body>
<div class="error-wrap">
    <div class="error-box">
        <div class="error-code">
            <%= statusCode == 404 ? "404" : statusCode == 500 ? "500" : statusCode %>
        </div>
        <div class="error-title">
            <%= statusCode == 404 ? "Page Not Found" : "Internal Server Error" %>
        </div>
        <div class="error-desc">
            <% if (statusCode == 404) { %>
                The page <strong><%= requestUri != null ? requestUri : "" %></strong>
                could not be found.
            <% } else { %>
                Something went wrong on our end. The error has been logged.
            <% } %>
        </div>
        <div style="display:flex;gap:12px;justify-content:center;flex-wrap:wrap;">
            <a href="<%= request.getContextPath() %>/dashboard.jsp" class="btn btn-primary">🏠 Dashboard</a>
            <a href="javascript:history.back()" class="btn btn-outline">← Go Back</a>
        </div>
    </div>
</div>
</body>
</html>

