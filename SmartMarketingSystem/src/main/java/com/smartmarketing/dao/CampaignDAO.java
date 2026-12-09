package com.smartmarketing.dao;

import com.smartmarketing.model.Campaign;
import com.smartmarketing.util.DBConnection;

import java.math.BigDecimal;
import java.sql.*;
import java.util.*;

public class CampaignDAO {

    // ── Add ──────────────────────────────────────────────────────────────────
    public boolean addCampaign(Campaign c) {
        String sql = "INSERT INTO campaigns (campaign_name,campaign_type,description,budget,start_date,end_date,status) VALUES (?,?,?,?,?,?,?)";
        try (Connection con = DBConnection.getConnection();
             PreparedStatement ps = con.prepareStatement(sql)) {
            ps.setString(1, c.getCampaignName()); ps.setString(2, c.getCampaignType());
            ps.setString(3, c.getDescription());  ps.setBigDecimal(4, c.getBudget());
            ps.setDate(5, c.getStartDate());      ps.setDate(6, c.getEndDate());
            ps.setString(7, c.getStatus());
            return ps.executeUpdate() > 0;
        } catch (SQLException e) { e.printStackTrace(); }
        return false;
    }

    // ── Get All ──────────────────────────────────────────────────────────────
    public List<Campaign> getAllCampaigns() {
        List<Campaign> list = new ArrayList<>();
        try (Connection con = DBConnection.getConnection();
             Statement st = con.createStatement();
             ResultSet rs = st.executeQuery("SELECT * FROM campaigns ORDER BY created_at DESC")) {
            while (rs.next()) list.add(mapRow(rs));
        } catch (SQLException e) { e.printStackTrace(); }
        return list;
    }

    // ── Get Active Campaigns ──────────────────────────────────────────────────
    public List<Campaign> getActiveCampaigns() {
        List<Campaign> list = new ArrayList<>();
        String sql = "SELECT * FROM campaigns WHERE status='Active' ORDER BY campaign_name";
        try (Connection con = DBConnection.getConnection();
             PreparedStatement ps = con.prepareStatement(sql);
             ResultSet rs = ps.executeQuery()) {
            while (rs.next()) list.add(mapRow(rs));
        } catch (SQLException e) { e.printStackTrace(); }
        return list;
    }

    // ── Get by ID ─────────────────────────────────────────────────────────────
    public Campaign getById(int id) {
        String sql = "SELECT * FROM campaigns WHERE campaign_id = ?";
        try (Connection con = DBConnection.getConnection();
             PreparedStatement ps = con.prepareStatement(sql)) {
            ps.setInt(1, id);
            try (ResultSet rs = ps.executeQuery()) { if (rs.next()) return mapRow(rs); }
        } catch (SQLException e) { e.printStackTrace(); }
        return null;
    }

    // ── Update ───────────────────────────────────────────────────────────────
    public boolean updateCampaign(Campaign c) {
        String sql = "UPDATE campaigns SET campaign_name=?,campaign_type=?,description=?,budget=?,start_date=?,end_date=?,status=? WHERE campaign_id=?";
        try (Connection con = DBConnection.getConnection();
             PreparedStatement ps = con.prepareStatement(sql)) {
            ps.setString(1, c.getCampaignName()); ps.setString(2, c.getCampaignType());
            ps.setString(3, c.getDescription());  ps.setBigDecimal(4, c.getBudget());
            ps.setDate(5, c.getStartDate());      ps.setDate(6, c.getEndDate());
            ps.setString(7, c.getStatus());       ps.setInt(8, c.getCampaignId());
            return ps.executeUpdate() > 0;
        } catch (SQLException e) { e.printStackTrace(); }
        return false;
    }

    // ── Update Status ─────────────────────────────────────────────────────────
    public boolean updateStatus(int id, String status) {
        String sql = "UPDATE campaigns SET status=? WHERE campaign_id=?";
        try (Connection con = DBConnection.getConnection();
             PreparedStatement ps = con.prepareStatement(sql)) {
            ps.setString(1, status); ps.setInt(2, id); return ps.executeUpdate() > 0;
        } catch (SQLException e) { e.printStackTrace(); }
        return false;
    }

    // ── Delete ───────────────────────────────────────────────────────────────
    public boolean deleteCampaign(int id) {
        String delEng = "DELETE FROM engagement WHERE campaign_id = ?";
        String sql    = "DELETE FROM campaigns WHERE campaign_id = ?";
        try (Connection con = DBConnection.getConnection()) {
            con.setAutoCommit(false);
            try (PreparedStatement ps1 = con.prepareStatement(delEng);
                 PreparedStatement ps2 = con.prepareStatement(sql)) {
                ps1.setInt(1, id);
                ps1.executeUpdate();
                ps2.setInt(1, id);
                int rows = ps2.executeUpdate();
                con.commit();
                return rows > 0;
            } catch (SQLException e) {
                con.rollback();
                e.printStackTrace();
            }
        } catch (SQLException e) { e.printStackTrace(); }
        return false;
    }

    // ── Aggregates ────────────────────────────────────────────────────────────
    public int getActiveCampaignCount() {
        String sql = "SELECT COUNT(*) FROM campaigns WHERE status='Active'";
        try (Connection con = DBConnection.getConnection();
             Statement st = con.createStatement();
             ResultSet rs = st.executeQuery(sql)) {
            if (rs.next()) return rs.getInt(1);
        } catch (SQLException e) { e.printStackTrace(); }
        return 0;
    }

    public BigDecimal getTotalBudget() {
        String sql = "SELECT COALESCE(SUM(budget),0) FROM campaigns";
        try (Connection con = DBConnection.getConnection();
             Statement st = con.createStatement();
             ResultSet rs = st.executeQuery(sql)) {
            if (rs.next()) return rs.getBigDecimal(1);
        } catch (SQLException e) { e.printStackTrace(); }
        return BigDecimal.ZERO;
    }

    // ── Helper ────────────────────────────────────────────────────────────────
    private Campaign mapRow(ResultSet rs) throws SQLException {
        Campaign c = new Campaign();
        c.setCampaignId(rs.getInt("campaign_id"));
        c.setCampaignName(rs.getString("campaign_name"));
        c.setCampaignType(rs.getString("campaign_type"));
        c.setDescription(rs.getString("description"));
        c.setBudget(rs.getBigDecimal("budget"));
        c.setStartDate(rs.getDate("start_date"));
        c.setEndDate(rs.getDate("end_date"));
        c.setStatus(rs.getString("status"));
        c.setCreatedAt(rs.getTimestamp("created_at"));
        return c;
    }
}
