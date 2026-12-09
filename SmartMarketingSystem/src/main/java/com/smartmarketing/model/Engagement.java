package com.smartmarketing.model;

import java.sql.Timestamp;

public class Engagement {
    private int       engagementId;
    private int       customerId;
    private int       campaignId;
    private String    interactionType;
    private Timestamp interactionDate;
    private String    conversionStatus;

    // Joined display fields (not columns)
    private String customerName;
    private String campaignName;

    public Engagement() {}

    // Getters
    public int       getEngagementId()     { return engagementId; }
    public int       getCustomerId()       { return customerId; }
    public int       getCampaignId()       { return campaignId; }
    public String    getInteractionType()  { return interactionType; }
    public Timestamp getInteractionDate()  { return interactionDate; }
    public String    getConversionStatus() { return conversionStatus; }
    public String    getCustomerName()     { return customerName; }
    public String    getCampaignName()     { return campaignName; }

    // Setters
    public void setEngagementId(int id)           { this.engagementId     = id; }
    public void setCustomerId(int id)             { this.customerId       = id; }
    public void setCampaignId(int id)             { this.campaignId       = id; }
    public void setInteractionType(String type)   { this.interactionType  = type; }
    public void setInteractionDate(Timestamp ts)  { this.interactionDate  = ts; }
    public void setConversionStatus(String status){ this.conversionStatus = status; }
    public void setCustomerName(String name)      { this.customerName     = name; }
    public void setCampaignName(String name)      { this.campaignName     = name; }
}

