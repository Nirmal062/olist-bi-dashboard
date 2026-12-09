package com.smartmarketing.controller;

import com.smartmarketing.util.ActivityFeed;
import jakarta.servlet.*;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;
import java.io.IOException;

/**
 * LogoutServlet — invalidates session and redirects to login page
 * with no-cache headers to block Back-button re-entry.
 */
@WebServlet("/LogoutServlet")
public class LogoutServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        // Prevent caching
        resp.setHeader("Cache-Control", "no-cache, no-store, must-revalidate");
        resp.setHeader("Pragma", "no-cache");
        resp.setDateHeader("Expires", 0);

        // Invalidate session
        HttpSession session = req.getSession(false);
        if (session != null) {
            Object adminName = session.getAttribute("adminName");
            if (adminName != null) {
                ActivityFeed.log("🚪", "Admin '" + adminName + "' logged out");
            }
            session.invalidate();
        }

        resp.sendRedirect(req.getContextPath() + "/login.jsp?msg=loggedout");
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        doGet(req, resp);
    }
}

