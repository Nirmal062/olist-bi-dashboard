package com.smartmarketing.controller;

import com.smartmarketing.dao.CustomerDAO;
import com.smartmarketing.model.Customer;
import com.smartmarketing.util.ActivityFeed;

import jakarta.servlet.*;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;
import java.io.IOException;
import java.util.List;
import java.util.regex.Pattern;

@WebServlet("/CustomerServlet")
public class CustomerServlet extends HttpServlet {

    private final CustomerDAO dao = new CustomerDAO();
    private static final Pattern EMAIL_RX = Pattern.compile("^[A-Za-z0-9+_.-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}$");
    private static final Pattern PHONE_RX = Pattern.compile("^[0-9]{10}$");

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        String action = req.getParameter("action");

        if ("delete".equals(action)) {
            int id = Integer.parseInt(req.getParameter("id"));
            if (dao.deleteCustomer(id)) {
                ActivityFeed.log("🗑", "Customer #" + id + " deleted");
                flash(req, "successMsg", "Customer deleted successfully.");
            } else {
                flash(req, "errorMsg", "Failed to delete customer.");
            }
            resp.sendRedirect(req.getContextPath() + "/CustomerServlet");
            return;
        }

        // Load list (with optional filter)
        String filter = req.getParameter("filter");
        List<Customer> customers = (filter != null && !filter.isEmpty())
                ? dao.getCustomersByType(filter)
                : dao.getAllCustomers();

        req.setAttribute("customers", customers);
        req.setAttribute("filter",    filter != null ? filter : "");
        req.getRequestDispatcher("/customers.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        String action = req.getParameter("action");

        if ("update".equals(action)) {
            handleUpdate(req, resp); return;
        }
        handleAdd(req, resp);
    }

    // ── Add ───────────────────────────────────────────────────────────────────
    private void handleAdd(HttpServletRequest req, HttpServletResponse resp)
            throws IOException {
        String name  = val(req.getParameter("customerName"));
        String email = val(req.getParameter("email"));
        String phone = val(req.getParameter("phone"));
        String city  = val(req.getParameter("city"));
        String type  = val(req.getParameter("customerType"));

        String err = validate(name, email, phone);
        if (err != null) { flash(req, "errorMsg", err); resp.sendRedirect(req.getContextPath() + "/CustomerServlet"); return; }

        Customer c = build(0, name, email, phone, city, type);
        if (dao.addCustomer(c)) {
            ActivityFeed.log("👤", "New customer '" + name + "' added");
            flash(req, "successMsg", "Customer '" + name + "' added successfully!");
        } else {
            flash(req, "errorMsg", "Failed to add customer. Please try again.");
        }
        resp.sendRedirect(req.getContextPath() + "/CustomerServlet");
    }

    // ── Update ────────────────────────────────────────────────────────────────
    private void handleUpdate(HttpServletRequest req, HttpServletResponse resp)
            throws IOException {
        int    id    = Integer.parseInt(req.getParameter("customerId"));
        String name  = val(req.getParameter("customerName"));
        String email = val(req.getParameter("email"));
        String phone = val(req.getParameter("phone"));
        String city  = val(req.getParameter("city"));
        String type  = val(req.getParameter("customerType"));

        String err = validate(name, email, phone);
        if (err != null) { flash(req, "errorMsg", err); resp.sendRedirect(req.getContextPath() + "/CustomerServlet"); return; }

        Customer c = build(id, name, email, phone, city, type);
        if (dao.updateCustomer(c)) {
            flash(req, "successMsg", "Customer '" + name + "' updated successfully!");
        } else {
            flash(req, "errorMsg", "Failed to update customer.");
        }
        resp.sendRedirect(req.getContextPath() + "/CustomerServlet");
    }

    // ── Helpers ───────────────────────────────────────────────────────────────
    private String validate(String name, String email, String phone) {
        if (name.isEmpty())                                return "Customer name is required.";
        if (email.isEmpty())                               return "Email is required.";
        if (!EMAIL_RX.matcher(email).matches())            return "Invalid email format.";
        if (!phone.isEmpty() && !PHONE_RX.matcher(phone).matches()) return "Phone must be exactly 10 digits.";
        return null;
    }

    private Customer build(int id, String name, String email, String phone, String city, String type) {
        Customer c = new Customer();
        c.setCustomerId(id); c.setCustomerName(name); c.setEmail(email);
        c.setPhone(phone);   c.setCity(city);          c.setCustomerType(type);
        return c;
    }

    private void flash(HttpServletRequest req, String key, String msg) {
        req.getSession().setAttribute(key, msg);
    }

    private String val(String s) { return s != null ? s.trim() : ""; }
}
