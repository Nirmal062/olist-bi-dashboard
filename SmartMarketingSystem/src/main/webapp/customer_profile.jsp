<%@ page language="java" contentType="text/html; charset=UTF-8" pageEncoding="UTF-8"
         import="com.smartmarketing.dao.*,com.smartmarketing.model.*,java.util.*" %>
<%
    response.setHeader("Cache-Control","no-cache, no-store, must-revalidate");
    response.setHeader("Pragma","no-cache"); response.setDateHeader("Expires",0);

    String idStr = request.getParameter("customerId");
    if (idStr == null || idStr.trim().isEmpty()) {
        response.sendRedirect(request.getContextPath() + "/CustomerServlet"); return;
    }

    int customerId = Integer.parseInt(idStr.trim());
    CustomerDAO   cDao  = new CustomerDAO();
    EngagementDAO eDao  = new EngagementDAO();

    Customer         customer    = cDao.getById(customerId);
    List<Engagement> engagements = eDao.getEngagementsByCustomer(customerId);

    if (customer == null) {
        response.sendRedirect(request.getContextPath() + "/CustomerServlet"); return;
    }
    String adminName = (String) session.getAttribute("adminName");
    java.text.SimpleDateFormat sdf = new java.text.SimpleDateFormat("dd MMM yyyy, HH:mm");
    String typeBadge = "Regular".equals(customer.getCustomerType()) ? "badge-regular"
                     : "Premium".equals(customer.getCustomerType()) ? "badge-premium" : "badge-new";
%>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
    <title><%= customer.getCustomerName() %> — Journey</title>
    <link rel="stylesheet" href="<%= request.getContextPath() %>/css/style.css"/>
    <style>
        .timeline { position:relative; padding-left:28px; }
        .timeline::before { content:''; position:absolute; left:9px; top:0; bottom:0;
                            width:2px; background:#e2e8f0; }
        .tl-item { position:relative; margin-bottom:20px; }
        .tl-dot  { position:absolute; left:-24px; top:4px; width:14px; height:14px;
                   border-radius:50%; border:2px solid #fff;
                   box-shadow:0 0 0 2px #2563eb; background:#2563eb; }
        .tl-dot.view       { background:#2563eb; box-shadow:0 0 0 2px #2563eb; }
        .tl-dot.click      { background:#7c3aed; box-shadow:0 0 0 2px #7c3aed; }
        .tl-dot.conversion { background:#16a34a; box-shadow:0 0 0 2px #16a34a; }
        .tl-dot.sent       { background:#d97706; box-shadow:0 0 0 2px #d97706; }
        .tl-card { background:#f8fafc; border:1px solid #e2e8f0; border-radius:10px;
                   padding:14px 16px; }
        .tl-card h4 { font-size:.92rem; font-weight:700; color:#1e293b; margin-bottom:4px; }
        .tl-card .meta { font-size:.78rem; color:#64748b; display:flex; gap:12px; flex-wrap:wrap; }
        .profile-header { display:flex; align-items:center; gap:20px; margin-bottom:28px; }
        .avatar { width:72px; height:72px; border-radius:50%; background:linear-gradient(135deg,#2563eb,#7c3aed);
                  display:flex; align-items:center; justify-content:center;
                  font-size:1.8rem; color:#fff; font-weight:700; flex-shrink:0; }
    </style>
</head>
<body>
<div class="wrapper">
    <aside class="sidebar">
        <div class="sidebar-brand"><h2>📊 Smart Marketing</h2><p>Admin: <%=adminName%></p></div>
        <ul class="sidebar-nav">
            <li><a href="dashboard.jsp"><span class="icon">🏠</span>Dashboard</a></li>
            <li><a href="CustomerServlet" class="active"><span class="icon">👥</span>Customers</a></li>
            <li><a href="CampaignServlet"><span class="icon">📣</span>Campaigns</a></li>
            <li><a href="EngagementServlet"><span class="icon">🔗</span>Engagement</a></li>
            <li><a href="LaunchCampaignServlet"><span class="icon">🚀</span>Launch Campaign</a></li>
        </ul>
        <div class="sidebar-footer"><a href="${pageContext.request.contextPath}/logout.jsp">🚪 Logout</a></div>
    </aside>

    <main class="main-content">
        <div style="margin-bottom:16px;">
            <a href="CustomerServlet" class="btn btn-outline btn-sm">← Back to Customers</a>
        </div>

        <!-- Profile Header -->
        <div class="card">
            <div class="profile-header">
                <div class="avatar"><%= customer.getCustomerName().substring(0,1).toUpperCase() %></div>
                <div>
                    <h2 style="font-size:1.4rem;font-weight:800;color:#1e293b;margin-bottom:4px;">
                        <%= customer.getCustomerName() %>
                        <span class="badge <%=typeBadge%>" style="margin-left:8px;font-size:.75rem;vertical-align:middle;"><%=customer.getCustomerType()%></span>
                    </h2>
                    <div style="color:#64748b;font-size:.88rem;display:flex;gap:16px;flex-wrap:wrap;margin-top:6px;">
                        <span>✉️ <%= customer.getEmail() %></span>
                        <%if(customer.getPhone()!=null&&!customer.getPhone().isEmpty()){%><span>📞 <%=customer.getPhone()%></span><%}%>
                        <%if(customer.getCity()!=null&&!customer.getCity().isEmpty()){%><span>📍 <%=customer.getCity()%></span><%}%>
                        <%if(customer.getCreatedAt()!=null){%><span>📅 Joined <%= new java.text.SimpleDateFormat("dd MMM yyyy").format(customer.getCreatedAt()) %></span><%}%>
                    </div>
                </div>
            </div>

            <!-- Stats row -->
            <div style="display:flex;gap:16px;flex-wrap:wrap;padding-top:16px;border-top:1px solid #e2e8f0;">
                <%
                    int views=0,clicks=0,convs=0,sent=0;
                    for(Engagement e:engagements){
                        String t=e.getInteractionType();
                        if("View".equals(t)) views++;
                        else if("Click".equals(t)) clicks++;
                        else if("Conversion".equals(t)) convs++;
                        else if("Sent".equals(t)) sent++;
                    }
                %>
                <div style="text-align:center;min-width:70px;"><div style="font-size:1.6rem;font-weight:800;color:#2563eb;"><%=views%></div><div style="font-size:.75rem;color:#64748b;">Views</div></div>
                <div style="text-align:center;min-width:70px;"><div style="font-size:1.6rem;font-weight:800;color:#7c3aed;"><%=clicks%></div><div style="font-size:.75rem;color:#64748b;">Clicks</div></div>
                <div style="text-align:center;min-width:70px;"><div style="font-size:1.6rem;font-weight:800;color:#16a34a;"><%=convs%></div><div style="font-size:.75rem;color:#64748b;">Conversions</div></div>
                <div style="text-align:center;min-width:70px;"><div style="font-size:1.6rem;font-weight:800;color:#d97706;"><%=sent%></div><div style="font-size:.75rem;color:#64748b;">Sent</div></div>
                <div style="text-align:center;min-width:70px;"><div style="font-size:1.6rem;font-weight:800;color:#1e293b;"><%=engagements.size()%></div><div style="font-size:.75rem;color:#64748b;">Total</div></div>
            </div>
        </div>

        <!-- Journey Timeline -->
        <div class="card">
            <div class="card-header"><h3>🗺️ Customer Journey Timeline</h3></div>
            <% if (engagements.isEmpty()) { %>
                <p style="color:#94a3b8;text-align:center;padding:30px;">No interactions recorded yet for this customer.</p>
            <% } else { %>
            <div class="timeline">
                <% for(Engagement e : engagements) {
                       String dotClass = "view";
                       String tb = "badge-view";
                       if("Click".equals(e.getInteractionType()))      { dotClass="click";      tb="badge-click"; }
                       if("Conversion".equals(e.getInteractionType())) { dotClass="conversion"; tb="badge-conversion"; }
                       if("Sent".equals(e.getInteractionType()))       { dotClass="sent";       tb="badge-planned"; }
                       String cb = "Yes".equals(e.getConversionStatus()) ? "badge-yes" : "badge-no";
                %>
                <div class="tl-item">
                    <div class="tl-dot <%=dotClass%>"></div>
                    <div class="tl-card">
                        <h4><%=e.getCampaignName()%></h4>
                        <div class="meta">
                            <span><span class="badge <%=tb%>"><%=e.getInteractionType()%></span></span>
                            <span>Converted: <span class="badge <%=cb%>"><%=e.getConversionStatus()%></span></span>
                            <span>🕐 <%=e.getInteractionDate()!=null?sdf.format(e.getInteractionDate()):"—"%></span>
                        </div>
                    </div>
                </div>
                <% } %>
            </div>
            <% } %>
        </div>
    </main>
</div>
</body>
</html>

