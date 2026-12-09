package com.smartmarketing.controller;

import com.smartmarketing.dao.CampaignDAO;
import com.smartmarketing.dao.CustomerDAO;
import com.smartmarketing.dao.EngagementDAO;
import com.smartmarketing.model.Campaign;
import com.smartmarketing.model.Customer;
import com.smartmarketing.util.ActivityFeed;

import jakarta.servlet.*;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;

@WebServlet("/LaunchCampaignServlet")
public class LaunchCampaignServlet extends HttpServlet {

    private final CampaignDAO   campaignDAO = new CampaignDAO();
    private final CustomerDAO   customerDAO = new CustomerDAO();
    private final EngagementDAO engDAO      = new EngagementDAO();

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        req.setAttribute("activeCampaigns", campaignDAO.getActiveCampaigns());
        req.setAttribute("cities",          customerDAO.getDistinctCities());
        req.getRequestDispatcher("/launch_campaign.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        String campaignIdStr = val(req.getParameter("campaignId"));
        String audienceType  = val(req.getParameter("audienceType"));
        String city          = val(req.getParameter("city"));
        String promoCode     = val(req.getParameter("promoCode"));

        if (campaignIdStr.isEmpty()) {
            req.getSession().setAttribute("errorMsg", "Please select a campaign.");
            resp.sendRedirect(req.getContextPath() + "/LaunchCampaignServlet");
            return;
        }

        int campaignId = Integer.parseInt(campaignIdStr);
        Campaign campaign = campaignDAO.getById(campaignId);
        if (campaign == null || !"Active".equals(campaign.getStatus())) {
            req.getSession().setAttribute("errorMsg", "Selected campaign is not Active.");
            resp.sendRedirect(req.getContextPath() + "/LaunchCampaignServlet");
            return;
        }

        // Get targeted customers
        List<Customer> targeted = customerDAO.getFilteredCustomers(
            audienceType.isEmpty() ? null : audienceType,
            city.isEmpty()         ? null : city);

        if (targeted.isEmpty()) {
            req.getSession().setAttribute("errorMsg", "No customers match the selected filters.");
            resp.sendRedirect(req.getContextPath() + "/LaunchCampaignServlet");
            return;
        }

        List<Integer> customerIds = new ArrayList<>();
        for (Customer c : targeted) customerIds.add(c.getCustomerId());

        int inserted = engDAO.bulkInsertEngagements(customerIds, campaignId, "Sent", "No");

        String promoNote = promoCode.isEmpty() ? "" : " with promo code [" + promoCode + "]";
        ActivityFeed.log("🚀",
            "Campaign '" + campaign.getCampaignName() + "' launched to " + inserted + " customers" + promoNote);

        req.getSession().setAttribute("successMsg",
            "✅ Campaign '" + campaign.getCampaignName() + "' launched" + promoNote +
            " → " + inserted + " customer(s) targeted!");
        resp.sendRedirect(req.getContextPath() + "/LaunchCampaignServlet");
    }

    private String val(String s) { return s != null ? s.trim() : ""; }
}

