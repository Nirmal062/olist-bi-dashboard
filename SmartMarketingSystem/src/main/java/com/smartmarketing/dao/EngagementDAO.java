package com.smartmarketing.dao;

import com.smartmarketing.model.Engagement;
import com.smartmarketing.util.DBConnection;

import java.sql.*;
import java.util.*;

public class EngagementDAO {

    // ── Add ──────────────────────────────────────────────────────────────────
    public boolean addEngagement(Engagement e) {
        String sql = "INSERT INTO engagement (customer_id,campaign_id,interaction_type,conversion_status) VALUES (?,?,?,?)";
        try (Connection con = DBConnection.getConnection();
             PreparedStatement ps = con.prepareStatement(sql)) {
            ps.setInt(1, e.getCustomerId()); ps.setInt(2, e.getCampaignId());
            ps.setString(3, e.getInteractionType()); ps.setString(4, e.getConversionStatus());
            return ps.executeUpdate() > 0;
        } catch (SQLException ex) { ex.printStackTrace(); }
        return false;
    }

    // ── Bulk Insert (Campaign Launch) ─────────────────────────────────────────
    public int bulkInsertEngagements(List<Integer> customerIds, int campaignId,
                                     String interactionType, String conversionStatus) {
        String sql = "INSERT INTO engagement (customer_id,campaign_id,interaction_type,conversion_status) VALUES (?,?,?,?)";
        int count = 0;
        try (Connection con = DBConnection.getConnection();
             PreparedStatement ps = con.prepareStatement(sql)) {
            con.setAutoCommit(false);
            for (int cid : customerIds) {
                ps.setInt(1, cid); ps.setInt(2, campaignId);
                ps.setString(3, interactionType); ps.setString(4, conversionStatus);
                ps.addBatch();
            }
            int[] results = ps.executeBatch();
            con.commit();
            for (int r : results) if (r > 0) count++;
        } catch (SQLException ex) { ex.printStackTrace(); }
        return count;
    }

    // ── Get All (joined) ──────────────────────────────────────────────────────
    public List<Engagement> getAllEngagements() {
        List<Engagement> list = new ArrayList<>();
        String sql = "SELECT e.*,c.customer_name,ca.campaign_name " +
                     "FROM engagement e " +
                     "JOIN customers c ON e.customer_id=c.customer_id " +
                     "JOIN campaigns ca ON e.campaign_id=ca.campaign_id " +
                     "ORDER BY e.interaction_date DESC";
        try (Connection con = DBConnection.getConnection();
             Statement st = con.createStatement();
             ResultSet rs = st.executeQuery(sql)) {
            while (rs.next()) list.add(mapRow(rs));
        } catch (SQLException ex) { ex.printStackTrace(); }
        return list;
    }

    // ── Get by Customer (Journey Timeline) ────────────────────────────────────
    public List<Engagement> getEngagementsByCustomer(int customerId) {
        List<Engagement> list = new ArrayList<>();
        String sql = "SELECT e.*,c.customer_name,ca.campaign_name " +
                     "FROM engagement e " +
                     "JOIN customers c  ON e.customer_id=c.customer_id " +
                     "JOIN campaigns ca ON e.campaign_id=ca.campaign_id " +
                     "WHERE e.customer_id=? ORDER BY e.interaction_date ASC";
        try (Connection con = DBConnection.getConnection();
             PreparedStatement ps = con.prepareStatement(sql)) {
            ps.setInt(1, customerId);
            try (ResultSet rs = ps.executeQuery()) { while (rs.next()) list.add(mapRow(rs)); }
        } catch (SQLException ex) { ex.printStackTrace(); }
        return list;
    }

    // ── Conversion Count for Auto-Upgrade ─────────────────────────────────────
    public int getConversionCountForCustomer(int customerId) {
        String sql = "SELECT COUNT(*) FROM engagement WHERE customer_id=? AND conversion_status='Yes'";
        try (Connection con = DBConnection.getConnection();
             PreparedStatement ps = con.prepareStatement(sql)) {
            ps.setInt(1, customerId);
            try (ResultSet rs = ps.executeQuery()) { if (rs.next()) return rs.getInt(1); }
        } catch (SQLException ex) { ex.printStackTrace(); }
        return 0;
    }

    // ── Conversion Rate ───────────────────────────────────────────────────────
    public double getConversionRate() {
        String sql = "SELECT COUNT(*) AS total, SUM(CASE WHEN conversion_status='Yes' THEN 1 ELSE 0 END) AS converted FROM engagement";
        try (Connection con = DBConnection.getConnection();
             Statement st = con.createStatement();
             ResultSet rs = st.executeQuery(sql)) {
            if (rs.next()) {
                int total = rs.getInt("total"), converted = rs.getInt("converted");
                if (total > 0) return (converted * 100.0) / total;
            }
        } catch (SQLException ex) { ex.printStackTrace(); }
        return 0.0;
    }

    // ── Top Campaign Analytics (table + charts) ───────────────────────────────
    // Returns String[8]: [name, type, status, views, clicks, conversions, conv_pct, budget]
    public List<String[]> getTopCampaignStats() {
        List<String[]> list = new ArrayList<>();
        String sql =
            "SELECT c.campaign_name, c.campaign_type, c.status, c.budget, " +
            "  COALESCE(SUM(CASE WHEN e.interaction_type='View'       THEN 1 ELSE 0 END),0) AS views, " +
            "  COALESCE(SUM(CASE WHEN e.interaction_type='Click'      THEN 1 ELSE 0 END),0) AS clicks, " +
            "  COALESCE(SUM(CASE WHEN e.interaction_type='Conversion' THEN 1 ELSE 0 END),0) AS conversions, " +
            "  COALESCE(COUNT(e.engagement_id),0) AS total, " +
            "  ROUND(COALESCE(SUM(CASE WHEN e.conversion_status='Yes' THEN 1 ELSE 0 END),0)" +
            "        *100.0/NULLIF(COALESCE(COUNT(e.engagement_id),0),0),1) AS conv_pct " +
            "FROM campaigns c LEFT JOIN engagement e ON c.campaign_id=e.campaign_id " +
            "GROUP BY c.campaign_id,c.campaign_name,c.campaign_type,c.status,c.budget " +
            "ORDER BY conversions DESC, total DESC LIMIT 5";
        try (Connection con = DBConnection.getConnection();
             Statement st = con.createStatement();
             ResultSet rs = st.executeQuery(sql)) {
            while (rs.next()) {
                list.add(new String[]{
                    rs.getString("campaign_name"),
                    rs.getString("campaign_type"),
                    rs.getString("status"),
                    String.valueOf(rs.getInt("views")),
                    String.valueOf(rs.getInt("clicks")),
                    String.valueOf(rs.getInt("conversions")),
                    rs.getString("conv_pct") != null ? rs.getString("conv_pct") + "%" : "0%",
                    rs.getString("budget")
                });
            }
        } catch (SQLException ex) { ex.printStackTrace(); }
        return list;
    }

    // ── Helper ────────────────────────────────────────────────────────────────
    private Engagement mapRow(ResultSet rs) throws SQLException {
        Engagement e = new Engagement();
        e.setEngagementId(rs.getInt("engagement_id"));
        e.setCustomerId(rs.getInt("customer_id"));
        e.setCampaignId(rs.getInt("campaign_id"));
        e.setInteractionType(rs.getString("interaction_type"));
        e.setInteractionDate(rs.getTimestamp("interaction_date"));
        e.setConversionStatus(rs.getString("conversion_status"));
        try { e.setCustomerName(rs.getString("customer_name")); } catch (SQLException ignored) {}
        try { e.setCampaignName(rs.getString("campaign_name")); } catch (SQLException ignored) {}
        return e;
    }
}
