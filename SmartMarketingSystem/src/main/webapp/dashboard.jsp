<%@ page language="java" contentType="text/html; charset=UTF-8" pageEncoding="UTF-8"
         import="com.smartmarketing.dao.*,com.smartmarketing.util.*,
                 java.math.BigDecimal,java.util.*" %>
<%
    response.setHeader("Cache-Control","no-cache, no-store, must-revalidate");
    response.setHeader("Pragma","no-cache"); response.setDateHeader("Expires",0);

    CustomerDAO   cDao    = new CustomerDAO();
    CampaignDAO   campDao = new CampaignDAO();
    EngagementDAO engDao  = new EngagementDAO();

    int        totalCustomers  = cDao.getTotalCustomers();
    int        activeCampaigns = campDao.getActiveCampaignCount();
    BigDecimal totalBudget     = campDao.getTotalBudget();
    double     conversionRate  = engDao.getConversionRate();
    List<String[]> topCampaigns = engDao.getTopCampaignStats();
    Map<String,Integer> typeBreakdown = cDao.getCustomerTypeBreakdown();
    LinkedList<String[]> activities  = ActivityFeed.getList();
    String adminName = (String) session.getAttribute("adminName");

    // Build JSON for bar chart
    StringBuilder campLabels = new StringBuilder("[");
    StringBuilder viewsArr   = new StringBuilder("[");
    StringBuilder clicksArr  = new StringBuilder("[");
    StringBuilder convArr    = new StringBuilder("[");
    for (int ci = 0; ci < topCampaigns.size(); ci++) {
        String[] r = topCampaigns.get(ci);
        if (ci > 0) { campLabels.append(","); viewsArr.append(","); clicksArr.append(","); convArr.append(","); }
        campLabels.append("'").append(r[0].replace("'","\\'")).append("'");
        viewsArr.append(r[3]!=null?r[3]:"0");
        clicksArr.append(r[4]!=null?r[4]:"0");
        convArr.append(r[5]!=null?r[5]:"0");
    }
    campLabels.append("]"); viewsArr.append("]"); clicksArr.append("]"); convArr.append("]");
%>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8"/><meta name="viewport" content="width=device-width, initial-scale=1.0"/>
    <title>Dashboard — Smart Marketing System</title>
    <link rel="stylesheet" href="<%= request.getContextPath() %>/css/style.css"/>
</head>
<body>
<div class="wrapper">
    <aside class="sidebar">
        <div class="sidebar-brand"><h2>📊 Smart Marketing</h2><p>Admin: <%= adminName %></p></div>
        <ul class="sidebar-nav">
            <li><a href="dashboard.jsp" class="active"><span class="icon">🏠</span>Dashboard</a></li>
            <li><a href="CustomerServlet"><span class="icon">👥</span>Customers</a></li>
            <li><a href="CampaignServlet"><span class="icon">📣</span>Campaigns</a></li>
            <li><a href="EngagementServlet"><span class="icon">🔗</span>Engagement</a></li>
            <li><a href="LaunchCampaignServlet"><span class="icon">🚀</span>Launch Campaign</a></li>
        </ul>
        <div class="sidebar-footer"><a href="${pageContext.request.contextPath}/logout.jsp">🚪 Logout</a></div>
    </aside>

    <main class="main-content">
        <div class="page-header">
            <h1>Dashboard</h1>
            <p>Welcome back, <strong><%= adminName %></strong>!</p>
        </div>

        <!-- KPI Cards -->
        <div class="stats-grid">
            <div class="stat-card blue"><div class="stat-icon">👥</div><div class="stat-info"><h3><%= totalCustomers %></h3><p>Total Customers</p></div></div>
            <div class="stat-card green"><div class="stat-icon">📣</div><div class="stat-info"><h3><%= activeCampaigns %></h3><p>Active Campaigns</p></div></div>
            <div class="stat-card purple"><div class="stat-icon">💰</div><div class="stat-info"><h3>₹<%= String.format("%,.0f",totalBudget) %></h3><p>Total Budget</p></div></div>
            <div class="stat-card orange"><div class="stat-icon">📈</div><div class="stat-info"><h3><%= String.format("%.1f",conversionRate) %>%</h3><p>Conversion Rate</p></div></div>
        </div>

        <!-- Charts Row -->
        <div style="display:grid;grid-template-columns:1fr 2fr;gap:20px;margin-bottom:24px;">
            <div class="card">
                <div class="card-header"><h3>🍩 Customer Segments</h3></div>
                <div style="display:flex;justify-content:center;padding:10px 0;">
                    <canvas id="segChart" style="max-height:220px;"></canvas>
                </div>
            </div>
            <div class="card">
                <div class="card-header"><h3>📊 Campaign Engagement</h3></div>
                <canvas id="engChart" style="max-height:220px;"></canvas>
            </div>
        </div>

        <!-- Top Campaigns + ROI -->
        <div class="card" style="margin-bottom:24px;">
            <div class="card-header"><h3>🏆 Top Performing Campaigns</h3></div>
            <div class="table-wrap">
                <table>
                    <thead><tr><th>Campaign</th><th>Type</th><th>Status</th><th>👁 Views</th><th>🖱 Clicks</th><th>✅ Conversions</th><th>Conv %</th><th>ROI</th></tr></thead>
                    <tbody>
                    <% if (topCampaigns.isEmpty()) { %>
                        <tr><td colspan="8" style="text-align:center;color:#94a3b8;padding:24px;">No engagement data yet.</td></tr>
                    <% } else { for (String[] r : topCampaigns) {
                           String sb = "badge-planned";
                           if ("Active".equals(r[2]))    sb = "badge-active";
                           if ("Completed".equals(r[2])) sb = "badge-completed";
                           int    convCount = r[5]!=null ? Integer.parseInt(r[5]) : 0;
                           double budget    = r[7]!=null ? Double.parseDouble(r[7]) : 0;
                           String roiClass, roiText, costNote;
                           if (convCount == 0) {
                               roiClass="badge-no"; roiText="Needs Boost"; costNote="";
                           } else {
                               double cpp = budget / convCount;
                               roiClass = cpp < 20000 ? "badge-yes" : "badge-active";
                               roiText  = cpp < 20000 ? "High ROI" : "Medium ROI";
                               costNote = " ₹" + String.format("%,.0f",cpp) + "/conv";
                           }
                    %>
                        <tr>
                            <td><strong><%= r[0] %></strong></td>
                            <td><%= r[1] %></td>
                            <td><span class="badge <%= sb %>"><%= r[2] %></span></td>
                            <td><%= r[3] %></td><td><%= r[4] %></td><td><%= r[5] %></td>
                            <td><strong><%= r[6] %></strong></td>
                            <td><span class="badge <%= roiClass %>"><%= roiText %></span><br/><small style="color:#64748b;font-size:.72rem;"><%= costNote %></small></td>
                        </tr>
                    <% } } %>
                    </tbody>
                </table>
            </div>
        </div>

        <!-- Activity Feed + Quick Actions -->
        <div style="display:grid;grid-template-columns:2fr 1fr;gap:20px;">
            <div class="card">
                <div class="card-header"><h3>📋 Recent Admin Activity</h3></div>
                <% if (activities.isEmpty()) { %>
                    <p style="color:#94a3b8;text-align:center;padding:20px;">No activity yet. Start using the system!</p>
                <% } else { %>
                <ul style="list-style:none;padding:0;margin:0;">
                <% for (String[] act : activities) { %>
                    <li style="display:flex;align-items:flex-start;gap:10px;padding:10px 0;border-bottom:1px solid #f1f5f9;">
                        <span style="font-size:1.2rem;line-height:1.5;"><%= act[0] %></span>
                        <div>
                            <div style="font-size:.88rem;color:#1e293b;font-weight:500;"><%= act[1] %></div>
                            <div style="font-size:.75rem;color:#94a3b8;margin-top:2px;"><%= act[2] %></div>
                        </div>
                    </li>
                <% } %>
                </ul>
                <% } %>
            </div>
            <div class="card">
                <div class="card-header"><h3>⚡ Quick Actions</h3></div>
                <div style="display:flex;flex-direction:column;gap:10px;">
                    <a href="CustomerServlet"       class="btn btn-primary">👥 Manage Customers</a>
                    <a href="CampaignServlet"        class="btn btn-success">📣 Manage Campaigns</a>
                    <a href="EngagementServlet"      class="btn btn-info">🔗 Log Engagement</a>
                    <a href="LaunchCampaignServlet"  class="btn btn-warning">🚀 Launch Campaign</a>
                </div>
            </div>
        </div>
    </main>
</div>

<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<script>
// Doughnut — Customer Segments
new Chart(document.getElementById('segChart'), {
    type: 'doughnut',
    data: {
        labels: ['Premium', 'Regular', 'New'],
        datasets: [{ data: [
            <%= typeBreakdown.getOrDefault("Premium",0) %>,
            <%= typeBreakdown.getOrDefault("Regular",0) %>,
            <%= typeBreakdown.getOrDefault("New",0) %>
        ], backgroundColor: ['#7c3aed','#2563eb','#f59e0b'], borderWidth:2 }]
    },
    options: { responsive:true, plugins:{ legend:{ position:'bottom' } } }
});

// Bar — Campaign Engagement
new Chart(document.getElementById('engChart'), {
    type: 'bar',
    data: {
        labels: <%= campLabels %>,
        datasets: [
            { label:'Views',       data:<%= viewsArr  %>, backgroundColor:'#93c5fd', borderRadius:4 },
            { label:'Clicks',      data:<%= clicksArr %>, backgroundColor:'#818cf8', borderRadius:4 },
            { label:'Conversions', data:<%= convArr   %>, backgroundColor:'#4ade80', borderRadius:4 }
        ]
    },
    options: {
        responsive:true,
        scales: { y:{ beginAtZero:true, ticks:{ precision:0 } } },
        plugins: { legend:{ position:'bottom' } }
    }
});
</script>
</body>
</html>
