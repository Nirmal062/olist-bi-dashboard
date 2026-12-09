package com.smartmarketing.util;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;

/**
 * DBConnection — centralised JDBC connection factory.
 *
 * HOW TO CONFIGURE:
 *   1. Set DB_PASSWORD to your MySQL root password (line marked ← CHANGE HERE).
 *   2. If your MySQL runs on a different port or host, update DB_URL accordingly.
 *   3. Make sure you have run  database/setup.sql  to create the schema.
 */
public class DBConnection {

    private static final String DB_URL      = "jdbc:mysql://localhost:3306/smart_marketing_db"
                                              + "?useSSL=false&serverTimezone=UTC&allowPublicKeyRetrieval=true";
    private static final String DB_USER     = "root";
    private static final String DB_PASSWORD = "242004";   // ← your MySQL password

    static {
        try {
            Class.forName("com.mysql.cj.jdbc.Driver");
        } catch (ClassNotFoundException e) {
            throw new ExceptionInInitializerError("MySQL JDBC Driver not found: " + e.getMessage());
        }
    }

    /**
     * Returns a new JDBC connection. Caller is responsible for closing it.
     */
    public static Connection getConnection() throws SQLException {
        return DriverManager.getConnection(DB_URL, DB_USER, DB_PASSWORD);
    }
}

