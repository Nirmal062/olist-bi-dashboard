<%@ page language="java" contentType="text/html; charset=UTF-8" pageEncoding="UTF-8"
         import="com.smartmarketing.util.ActivityFeed" %>
<%
    response.setHeader("Cache-Control", "no-cache, no-store, must-revalidate");
    response.setHeader("Pragma", "no-cache");
    response.setDateHeader("Expires", 0);

    if (session != null) {
        Object adminName = session.getAttribute("adminName");
        if (adminName != null) {
            ActivityFeed.log("🚪", "Admin '" + adminName + "' logged out");
        }
        session.invalidate();
    }

    response.sendRedirect(request.getContextPath() + "/login.jsp?msg=loggedout");
%>
