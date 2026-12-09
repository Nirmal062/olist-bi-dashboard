package com.smartmarketing.model;

import java.sql.Timestamp;

public class Customer {
    private int       customerId;
    private String    customerName;
    private String    email;
    private String    phone;
    private String    city;
    private String    customerType;
    private Timestamp createdAt;

    public Customer() {}

    // Getters
    public int       getCustomerId()   { return customerId; }
    public String    getCustomerName() { return customerName; }
    public String    getEmail()        { return email; }
    public String    getPhone()        { return phone; }
    public String    getCity()         { return city; }
    public String    getCustomerType() { return customerType; }
    public Timestamp getCreatedAt()    { return createdAt; }

    // Setters
    public void setCustomerId(int id)          { this.customerId   = id; }
    public void setCustomerName(String name)   { this.customerName = name; }
    public void setEmail(String email)         { this.email        = email; }
    public void setPhone(String phone)         { this.phone        = phone; }
    public void setCity(String city)           { this.city         = city; }
    public void setCustomerType(String type)   { this.customerType = type; }
    public void setCreatedAt(Timestamp ts)     { this.createdAt    = ts; }
}

