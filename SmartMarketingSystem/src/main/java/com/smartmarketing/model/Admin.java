package com.smartmarketing.model;

public class Admin {
    private int    adminId;
    private String username;
    private String password;

    public Admin() {}
    public Admin(int adminId, String username, String password) {
        this.adminId  = adminId;
        this.username = username;
        this.password = password;
    }

    public int    getAdminId()  { return adminId; }
    public String getUsername() { return username; }
    public String getPassword() { return password; }

    public void setAdminId(int adminId)    { this.adminId  = adminId; }
    public void setUsername(String u)      { this.username = u; }
    public void setPassword(String p)      { this.password = p; }
}

