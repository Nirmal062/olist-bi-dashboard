package com.smartmarketing.controller;

import com.smartmarketing.dao.AdminDAO;
import com.smartmarketing.util.ActivityFeed;

import jakarta.servlet.*;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;
import java.io.IOException;

/**
 * RegisterServlet — stores passwords as plain text (no hashing).
 */
@WebServlet("/RegisterServlet")
public class RegisterServlet extends HttpServlet {

    private final AdminDAO adminDAO = new AdminDAO();

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.getRequestDispatcher("/register.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        String username = req.getParameter("username") != null ? req.getParameter("username").trim() : "";
        String password = req.getParameter("password") != null ? req.getParameter("password").trim() : "";
        String confirm  = req.getParameter("confirm")  != null ? req.getParameter("confirm").trim()  : "";

        // ── Backend validation ──────────────────────────────────────────────
        if (username.isEmpty() || password.isEmpty() || confirm.isEmpty()) {
            forward(req, resp, "All fields are required.");
            return;
        }
        if (username.length() < 3) {
            forward(req, resp, "Username must be at least 3 characters.");
            return;
        }
        if (password.length() < 6) {
            forward(req, resp, "Password must be at least 6 characters.");
            return;
        }
        if (!password.equals(confirm)) {
            forward(req, resp, "Passwords do not match.");
            return;
        }
        if (adminDAO.usernameExists(username)) {
            forward(req, resp, "Username '" + username + "' is already taken. Choose another.");
            return;
        }

        // ── Store plain-text password directly ──────────────────────────────
        boolean ok = adminDAO.registerAdmin(username, password);

        if (ok) {
            ActivityFeed.log("🆕", "New admin '" + username + "' registered");
            req.getSession().setAttribute("successMsg", "Account created! Please log in.");
            resp.sendRedirect(req.getContextPath() + "/login.jsp");
        } else {
            forward(req, resp, "Registration failed. Please try again.");
        }
    }

    private void forward(HttpServletRequest req, HttpServletResponse resp, String error)
            throws ServletException, IOException {
        req.setAttribute("errorMsg", error);
        req.getRequestDispatcher("/register.jsp").forward(req, resp);
    }
}
