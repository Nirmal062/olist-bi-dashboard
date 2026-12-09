package com.smartmarketing.model;

import java.math.BigDecimal;
import java.sql.Date;
import java.sql.Timestamp;

public class Campaign {
    private int        campaignId;
    private String     campaignName;
    private String     campaignType;
    private String     description;
    private BigDecimal budget;
    private Date       startDate;
    private Date       endDate;
    private String     status;
    private Timestamp  createdAt;

    public Campaign() {}

    // Getters
    public int        getCampaignId()   { return campaignId; }
    public String     getCampaignName() { return campaignName; }
    public String     getCampaignType() { return campaignType; }
    public String     getDescription()  { return description; }
    public BigDecimal getBudget()       { return budget; }
    public Date       getStartDate()    { return startDate; }
    public Date       getEndDate()      { return endDate; }
    public String     getStatus()       { return status; }
    public Timestamp  getCreatedAt()    { return createdAt; }

    // Setters
    public void setCampaignId(int id)          { this.campaignId   = id; }
    public void setCampaignName(String name)   { this.campaignName = name; }
    public void setCampaignType(String type)   { this.campaignType = type; }
    public void setDescription(String desc)    { this.description  = desc; }
    public void setBudget(BigDecimal budget)   { this.budget       = budget; }
    public void setStartDate(Date d)           { this.startDate    = d; }
    public void setEndDate(Date d)             { this.endDate      = d; }
    public void setStatus(String status)       { this.status       = status; }
    public void setCreatedAt(Timestamp ts)     { this.createdAt    = ts; }
}

