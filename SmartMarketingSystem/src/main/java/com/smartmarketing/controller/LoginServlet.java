package com.smartmarketing.controller;

import com.smartmarketing.dao.AdminDAO;
import com.smartmarketing.model.Admin;
import com.smartmarketing.util.ActivityFeed;

import jakarta.servlet.*;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;
import java.io.IOException;

@WebServlet("/LoginServlet")
public class LoginServlet extends HttpServlet {

    private final AdminDAO adminDAO = new AdminDAO();

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        String username = req.getParameter("username");
        String password = req.getParameter("password");

        if (username == null || username.trim().isEmpty() ||
            password == null || password.trim().isEmpty()) {
            req.setAttribute("errorMsg", "Username and password are required.");
            req.getRequestDispatcher("/login.jsp").forward(req, resp);
            return;
        }

        Admin admin = adminDAO.validate(username.trim(), password);
        if (admin != null) {
            HttpSession session = req.getSession(true);
            session.setAttribute("admin",     admin);
            session.setAttribute("adminName", admin.getUsername());
            ActivityFeed.log("🔐",
                "Admin '" + admin.getUsername() + "' logged in");
            resp.sendRedirect(req.getContextPath() + "/dashboard.jsp");
        } else {
            req.setAttribute("errorMsg", "Invalid username or password.");
            req.getRequestDispatcher("/login.jsp").forward(req, resp);
        }
    }

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        HttpSession session = req.getSession(false);
        if (session != null && session.getAttribute("admin") != null) {
            resp.sendRedirect(req.getContextPath() + "/dashboard.jsp");
            return;
        }
        resp.sendRedirect(req.getContextPath() + "/login.jsp");
    }
}
