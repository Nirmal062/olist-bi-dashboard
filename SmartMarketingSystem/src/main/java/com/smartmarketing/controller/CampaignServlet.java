package com.smartmarketing.controller;

import com.smartmarketing.dao.CampaignDAO;
import com.smartmarketing.model.Campaign;
import com.smartmarketing.util.ActivityFeed;

import jakarta.servlet.*;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;
import java.io.IOException;
import java.math.BigDecimal;
import java.sql.Date;
import java.util.List;

@WebServlet("/CampaignServlet")
public class CampaignServlet extends HttpServlet {

    private final CampaignDAO dao = new CampaignDAO();

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        String action = req.getParameter("action");

        if ("delete".equals(action)) {
            int id = Integer.parseInt(req.getParameter("id"));
            if (dao.deleteCampaign(id)) {
                ActivityFeed.log("🗑", "Campaign #" + id + " deleted");
                flash(req, "successMsg", "Campaign deleted successfully.");
            } else {
                flash(req, "errorMsg", "Failed to delete campaign.");
            }
            resp.sendRedirect(req.getContextPath() + "/CampaignServlet");
            return;
        }
        if ("updateStatus".equals(action)) {
            dao.updateStatus(Integer.parseInt(req.getParameter("id")), req.getParameter("status"));
            resp.sendRedirect(req.getContextPath() + "/CampaignServlet");
            return;
        }

        List<Campaign> campaigns = dao.getAllCampaigns();
        req.setAttribute("campaigns", campaigns);
        req.getRequestDispatcher("/campaigns.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        String action = req.getParameter("action");
        if ("update".equals(action)) { handleUpdate(req, resp); return; }
        handleAdd(req, resp);
    }

    // ── Add ───────────────────────────────────────────────────────────────────
    private void handleAdd(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        Campaign c = new Campaign();
        String err = bindAndValidate(req, c);
        if (err != null) { flash(req, "errorMsg", err); resp.sendRedirect(req.getContextPath() + "/CampaignServlet"); return; }

        if (dao.addCampaign(c)) {
            ActivityFeed.log("📣", "Campaign '" + c.getCampaignName() + "' created");
            flash(req, "successMsg", "Campaign '" + c.getCampaignName() + "' created!");
        } else {
            flash(req, "errorMsg", "Failed to create campaign.");
        }
        resp.sendRedirect(req.getContextPath() + "/CampaignServlet");
    }

    // ── Update ────────────────────────────────────────────────────────────────
    private void handleUpdate(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        Campaign c = new Campaign();
        c.setCampaignId(Integer.parseInt(req.getParameter("campaignId")));
        String err = bindAndValidate(req, c);
        if (err != null) { flash(req, "errorMsg", err); resp.sendRedirect(req.getContextPath() + "/CampaignServlet"); return; }

        if (dao.updateCampaign(c)) {
            flash(req, "successMsg", "Campaign '" + c.getCampaignName() + "' updated!");
        } else {
            flash(req, "errorMsg", "Failed to update campaign.");
        }
        resp.sendRedirect(req.getContextPath() + "/CampaignServlet");
    }

    // ── Shared bind + validate ────────────────────────────────────────────────
    private String bindAndValidate(HttpServletRequest req, Campaign c) {
        String name      = val(req.getParameter("campaignName"));
        String type      = val(req.getParameter("campaignType"));
        String desc      = val(req.getParameter("description"));
        String budgetStr = val(req.getParameter("budget"));
        String startStr  = val(req.getParameter("startDate"));
        String endStr    = val(req.getParameter("endDate"));
        String status    = val(req.getParameter("status"));

        if (name.isEmpty())    return "Campaign name is required.";
        if (type.isEmpty())    return "Campaign type is required.";
        if (budgetStr.isEmpty()) return "Budget is required.";

        BigDecimal budget;
        try { budget = new BigDecimal(budgetStr); } catch (NumberFormatException e) { return "Invalid budget value."; }
        if (budget.compareTo(BigDecimal.ZERO) <= 0) return "Budget must be greater than 0.";
        if (startStr.isEmpty()) return "Start date is required.";
        if (endStr.isEmpty())   return "End date is required.";

        Date startDate, endDate;
        try { startDate = Date.valueOf(startStr); endDate = Date.valueOf(endStr); }
        catch (IllegalArgumentException e) { return "Invalid date format."; }
        if (endDate.before(startDate)) return "End date must be on or after start date.";

        c.setCampaignName(name); c.setCampaignType(type); c.setDescription(desc);
        c.setBudget(budget);     c.setStartDate(startDate); c.setEndDate(endDate);
        c.setStatus(status.isEmpty() ? "Planned" : status);
        return null;
    }

    private void flash(HttpServletRequest req, String key, String msg) { req.getSession().setAttribute(key, msg); }
    private String val(String s) { return s != null ? s.trim() : ""; }
}
