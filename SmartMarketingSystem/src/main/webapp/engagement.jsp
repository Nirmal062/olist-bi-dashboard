<%@ page language="java" contentType="text/html; charset=UTF-8" pageEncoding="UTF-8"
         import="com.smartmarketing.model.*,java.util.List" %>
<%
    response.setHeader("Cache-Control","no-cache, no-store, must-revalidate");
    response.setHeader("Pragma","no-cache"); response.setDateHeader("Expires",0);
    List<Customer>   customers   = (List<Customer>)   request.getAttribute("customers");
    List<Campaign>   campaigns   = (List<Campaign>)   request.getAttribute("campaigns");
    List<Engagement> engagements = (List<Engagement>) request.getAttribute("engagements");
    String adminName  = (String) session.getAttribute("adminName");
    String successMsg = (String) session.getAttribute("successMsg");
    String errorMsg   = (String) session.getAttribute("errorMsg");
    String upgradeMsg = (String) session.getAttribute("upgradeMsg");
    if (successMsg!=null) session.removeAttribute("successMsg");
    if (errorMsg!=null)   session.removeAttribute("errorMsg");
    if (upgradeMsg!=null) session.removeAttribute("upgradeMsg");
%>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
    <title>Engagement — Smart Marketing System</title>
    <link rel="stylesheet" href="<%= request.getContextPath() %>/css/style.css"/>
</head>
<body>
<div class="wrapper">
    <aside class="sidebar">
        <div class="sidebar-brand"><h2>📊 Smart Marketing</h2><p>Admin: <%=adminName%></p></div>
        <ul class="sidebar-nav">
            <li><a href="dashboard.jsp"><span class="icon">🏠</span>Dashboard</a></li>
            <li><a href="CustomerServlet"><span class="icon">👥</span>Customers</a></li>
            <li><a href="CampaignServlet"><span class="icon">📣</span>Campaigns</a></li>
            <li><a href="EngagementServlet" class="active"><span class="icon">🔗</span>Engagement</a></li>
            <li><a href="LaunchCampaignServlet"><span class="icon">🚀</span>Launch Campaign</a></li>
        </ul>
        <div class="sidebar-footer"><a href="${pageContext.request.contextPath}/logout.jsp">🚪 Logout</a></div>
    </aside>

    <main class="main-content">
        <div class="page-header"><h1>🔗 Engagement Tracker</h1><p>Log and monitor customer interactions.</p></div>

        <%if(upgradeMsg!=null){%><div class="alert alert-success" style="border-left-color:#7c3aed;"><%=upgradeMsg%></div><%}%>
        <%if(successMsg!=null){%><div class="alert alert-success">✅ <%=successMsg%></div><%}%>
        <%if(errorMsg!=null){%><div class="alert alert-error">⚠️ <%=errorMsg%></div><%}%>

        <div class="card">
            <div class="card-header"><h3>📝 Log New Interaction</h3></div>
            <form action="${pageContext.request.contextPath}/EngagementServlet" method="post">
                <div class="form-grid">
                    <div class="form-group"><label>Customer *</label>
                        <select name="customerId" required>
                            <option value="">— Select Customer —</option>
                            <%if(customers!=null) for(Customer c:customers){%>
                            <option value="<%=c.getCustomerId()%>"><%=c.getCustomerName()%> (<%=c.getEmail()%>)</option>
                            <%}%>
                        </select>
                    </div>
                    <div class="form-group"><label>Campaign *</label>
                        <select name="campaignId" required>
                            <option value="">— Select Campaign —</option>
                            <%if(campaigns!=null) for(Campaign c:campaigns){%>
                            <option value="<%=c.getCampaignId()%>"><%=c.getCampaignName()%> [<%=c.getStatus()%>]</option>
                            <%}%>
                        </select>
                    </div>
                    <div class="form-group"><label>Interaction Type *</label>
                        <select name="interactionType" required>
                            <option value="">— Select —</option>
                            <option>View</option><option>Click</option><option>Conversion</option>
                        </select>
                    </div>
                    <div class="form-group"><label>Converted? *</label>
                        <select name="conversionStatus" required>
                            <option value="">— Select —</option>
                            <option value="Yes">Yes</option><option value="No">No</option>
                        </select>
                    </div>
                </div>
                <button type="submit" class="btn btn-primary">📌 Log Interaction</button>
            </form>
        </div>

        <div class="card">
            <div class="card-header"><h3>📊 Engagement Log <%if(engagements!=null){%>(<%=engagements.size()%>)<%}%></h3></div>
            <div class="table-wrap">
                <table>
                    <thead><tr><th>#</th><th>Customer</th><th>Campaign</th><th>Interaction</th><th>Date</th><th>Converted?</th></tr></thead>
                    <tbody>
                    <%if(engagements==null||engagements.isEmpty()){%>
                        <tr><td colspan="6" style="text-align:center;color:#94a3b8;padding:30px;">No engagement records yet.</td></tr>
                    <%} else { int i=1; java.text.SimpleDateFormat sdf=new java.text.SimpleDateFormat("dd MMM yyyy, HH:mm");
                       for(Engagement e:engagements){
                           String tb="badge-view";
                           if("Click".equals(e.getInteractionType()))      tb="badge-click";
                           if("Conversion".equals(e.getInteractionType())) tb="badge-conversion";
                           if("Sent".equals(e.getInteractionType()))       tb="badge-planned";
                           String cb="Yes".equals(e.getConversionStatus())?"badge-yes":"badge-no";
                    %>
                        <tr>
                            <td><%=i++%></td>
                            <td><strong><%=e.getCustomerName()%></strong></td>
                            <td><%=e.getCampaignName()%></td>
                            <td><span class="badge <%=tb%>"><%=e.getInteractionType()%></span></td>
                            <td><%=e.getInteractionDate()!=null?sdf.format(e.getInteractionDate()):"—"%></td>
                            <td><span class="badge <%=cb%>"><%=e.getConversionStatus()%></span></td>
                        </tr>
                    <%}}%>
                    </tbody>
                </table>
            </div>
        </div>
    </main>
</div>
</body>
</html>
