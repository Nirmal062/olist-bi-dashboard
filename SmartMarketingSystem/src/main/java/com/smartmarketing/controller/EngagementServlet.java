package com.smartmarketing.controller;

import com.smartmarketing.dao.CustomerDAO;
import com.smartmarketing.dao.CampaignDAO;
import com.smartmarketing.dao.EngagementDAO;
import com.smartmarketing.model.Customer;
import com.smartmarketing.model.Campaign;
import com.smartmarketing.model.Engagement;
import com.smartmarketing.util.ActivityFeed;

import jakarta.servlet.*;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;
import java.io.IOException;
import java.util.List;

@WebServlet("/EngagementServlet")
public class EngagementServlet extends HttpServlet {

    private final EngagementDAO engDAO      = new EngagementDAO();
    private final CustomerDAO   customerDAO = new CustomerDAO();
    private final CampaignDAO   campaignDAO = new CampaignDAO();

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        loadPage(req);
        req.getRequestDispatcher("/engagement.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        int    customerId        = Integer.parseInt(req.getParameter("customerId"));
        int    campaignId        = Integer.parseInt(req.getParameter("campaignId"));
        String interactionType   = req.getParameter("interactionType");
        String conversionStatus  = req.getParameter("conversionStatus");

        Engagement e = new Engagement();
        e.setCustomerId(customerId);
        e.setCampaignId(campaignId);
        e.setInteractionType(interactionType);
        e.setConversionStatus(conversionStatus);

        boolean ok = engDAO.addEngagement(e);
        if (ok) {
            Customer cust = customerDAO.getById(customerId);
            String custName = cust != null ? cust.getCustomerName() : "ID#" + customerId;
            ActivityFeed.log("🔗",
                "Interaction '" + interactionType + "' logged for " + custName);

            // ── Auto-upgrade to Premium if >= 3 conversions ──────────────────
            if ("Yes".equalsIgnoreCase(conversionStatus)) {
                int totalConversions = engDAO.getConversionCountForCustomer(customerId);
                if (totalConversions >= 3 && cust != null && !"Premium".equals(cust.getCustomerType())) {
                    boolean upgraded = customerDAO.upgradeCustomerType(customerId, "Premium");
                    if (upgraded) {
                        req.getSession().setAttribute("upgradeMsg",
                            "🏆 Customer '" + custName + "' automatically upgraded to Premium tier! (3+ conversions)");
                        ActivityFeed.log("🏆",
                            "Customer '" + custName + "' auto-upgraded to Premium tier");
                    }
                }
            }
            req.getSession().setAttribute("successMsg", "Interaction logged successfully!");
        } else {
            req.getSession().setAttribute("errorMsg", "Failed to log interaction.");
        }
        resp.sendRedirect(req.getContextPath() + "/EngagementServlet");
    }

    private void loadPage(HttpServletRequest req) {
        req.setAttribute("customers",   customerDAO.getAllCustomers());
        req.setAttribute("campaigns",   campaignDAO.getAllCampaigns());
        req.setAttribute("engagements", engDAO.getAllEngagements());
    }
}
