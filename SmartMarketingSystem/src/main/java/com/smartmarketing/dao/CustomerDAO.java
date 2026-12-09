package com.smartmarketing.dao;

import com.smartmarketing.model.Customer;
import com.smartmarketing.util.DBConnection;

import java.sql.*;
import java.util.*;

public class CustomerDAO {

    // ── Add ──────────────────────────────────────────────────────────────────
    public boolean addCustomer(Customer c) {
        String sql = "INSERT INTO customers (customer_name, email, phone, city, customer_type) VALUES (?,?,?,?,?)";
        try (Connection con = DBConnection.getConnection();
             PreparedStatement ps = con.prepareStatement(sql)) {
            ps.setString(1, c.getCustomerName()); ps.setString(2, c.getEmail());
            ps.setString(3, c.getPhone());        ps.setString(4, c.getCity());
            ps.setString(5, c.getCustomerType());
            return ps.executeUpdate() > 0;
        } catch (SQLException e) { e.printStackTrace(); }
        return false;
    }

    // ── Get All ──────────────────────────────────────────────────────────────
    public List<Customer> getAllCustomers() { return getCustomersByType(null); }

    // ── Get by Type (null = all) ──────────────────────────────────────────────
    public List<Customer> getCustomersByType(String type) {
        List<Customer> list = new ArrayList<>();
        String sql = (type == null || type.isEmpty())
                ? "SELECT * FROM customers ORDER BY created_at DESC"
                : "SELECT * FROM customers WHERE customer_type = ? ORDER BY created_at DESC";
        try (Connection con = DBConnection.getConnection();
             PreparedStatement ps = con.prepareStatement(sql)) {
            if (type != null && !type.isEmpty()) ps.setString(1, type);
            try (ResultSet rs = ps.executeQuery()) { while (rs.next()) list.add(mapRow(rs)); }
        } catch (SQLException e) { e.printStackTrace(); }
        return list;
    }

    // ── Get by ID ─────────────────────────────────────────────────────────────
    public Customer getById(int id) {
        String sql = "SELECT * FROM customers WHERE customer_id = ?";
        try (Connection con = DBConnection.getConnection();
             PreparedStatement ps = con.prepareStatement(sql)) {
            ps.setInt(1, id);
            try (ResultSet rs = ps.executeQuery()) { if (rs.next()) return mapRow(rs); }
        } catch (SQLException e) { e.printStackTrace(); }
        return null;
    }

    // ── Update ───────────────────────────────────────────────────────────────
    public boolean updateCustomer(Customer c) {
        String sql = "UPDATE customers SET customer_name=?, email=?, phone=?, city=?, customer_type=? WHERE customer_id=?";
        try (Connection con = DBConnection.getConnection();
             PreparedStatement ps = con.prepareStatement(sql)) {
            ps.setString(1, c.getCustomerName()); ps.setString(2, c.getEmail());
            ps.setString(3, c.getPhone());        ps.setString(4, c.getCity());
            ps.setString(5, c.getCustomerType()); ps.setInt(6, c.getCustomerId());
            return ps.executeUpdate() > 0;
        } catch (SQLException e) { e.printStackTrace(); }
        return false;
    }

    // ── Upgrade Type ─────────────────────────────────────────────────────────
    public boolean upgradeCustomerType(int id, String newType) {
        String sql = "UPDATE customers SET customer_type=? WHERE customer_id=? AND customer_type != ?";
        try (Connection con = DBConnection.getConnection();
             PreparedStatement ps = con.prepareStatement(sql)) {
            ps.setString(1, newType); ps.setInt(2, id); ps.setString(3, newType);
            return ps.executeUpdate() > 0;
        } catch (SQLException e) { e.printStackTrace(); }
        return false;
    }

    // ── Delete ───────────────────────────────────────────────────────────────
    public boolean deleteCustomer(int id) {
        String delEng = "DELETE FROM engagement WHERE customer_id = ?";
        String sql    = "DELETE FROM customers WHERE customer_id = ?";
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

    // ── Counts ────────────────────────────────────────────────────────────────
    public int getTotalCustomers() {
        try (Connection con = DBConnection.getConnection();
             Statement st = con.createStatement();
             ResultSet rs = st.executeQuery("SELECT COUNT(*) FROM customers")) {
            if (rs.next()) return rs.getInt(1);
        } catch (SQLException e) { e.printStackTrace(); }
        return 0;
    }

    // ── Type Breakdown for Chart ──────────────────────────────────────────────
    public Map<String, Integer> getCustomerTypeBreakdown() {
        Map<String, Integer> map = new LinkedHashMap<>();
        map.put("Premium", 0); map.put("Regular", 0); map.put("New", 0);
        String sql = "SELECT customer_type, COUNT(*) AS cnt FROM customers GROUP BY customer_type";
        try (Connection con = DBConnection.getConnection();
             Statement st = con.createStatement();
             ResultSet rs = st.executeQuery(sql)) {
            while (rs.next()) {
                String t = rs.getString("customer_type");
                map.merge(t, rs.getInt("cnt"), Integer::sum);
            }
        } catch (SQLException e) { e.printStackTrace(); }
        return map;
    }

    // ── Filtered for Campaign Launch ──────────────────────────────────────────
    public List<Customer> getFilteredCustomers(String type, String city) {
        List<Customer> list = new ArrayList<>();
        StringBuilder sql = new StringBuilder("SELECT * FROM customers WHERE 1=1");
        if (type != null && !type.isEmpty()) sql.append(" AND customer_type = ?");
        if (city != null && !city.isEmpty()) sql.append(" AND city = ?");
        sql.append(" ORDER BY customer_name");
        try (Connection con = DBConnection.getConnection();
             PreparedStatement ps = con.prepareStatement(sql.toString())) {
            int i = 1;
            if (type != null && !type.isEmpty()) ps.setString(i++, type);
            if (city != null && !city.isEmpty()) ps.setString(i++, city);
            try (ResultSet rs = ps.executeQuery()) { while (rs.next()) list.add(mapRow(rs)); }
        } catch (SQLException e) { e.printStackTrace(); }
        return list;
    }

    // ── Distinct Cities ───────────────────────────────────────────────────────
    public List<String> getDistinctCities() {
        List<String> cities = new ArrayList<>();
        String sql = "SELECT DISTINCT city FROM customers WHERE city IS NOT NULL AND city <> '' ORDER BY city";
        try (Connection con = DBConnection.getConnection();
             Statement st = con.createStatement();
             ResultSet rs = st.executeQuery(sql)) {
            while (rs.next()) cities.add(rs.getString("city"));
        } catch (SQLException e) { e.printStackTrace(); }
        return cities;
    }

    // ── Helper ────────────────────────────────────────────────────────────────
    private Customer mapRow(ResultSet rs) throws SQLException {
        Customer c = new Customer();
        c.setCustomerId(rs.getInt("customer_id"));
        c.setCustomerName(rs.getString("customer_name"));
        c.setEmail(rs.getString("email"));
        c.setPhone(rs.getString("phone"));
        c.setCity(rs.getString("city"));
        c.setCustomerType(rs.getString("customer_type"));
        c.setCreatedAt(rs.getTimestamp("created_at"));
        return c;
    }
}
