<%@ page language="java" contentType="text/html; charset=UTF-8" pageEncoding="UTF-8"
         import="com.smartmarketing.model.Campaign,java.util.List" %>
<%!
    private String esc(String s) {
        if (s == null) return "";
        return s.replace("&", "&amp;").replace("\"", "&quot;").replace("<", "&lt;").replace(">", "&gt;");
    }
%>
<%
    response.setHeader("Cache-Control","no-cache, no-store, must-revalidate");
    response.setHeader("Pragma","no-cache"); response.setDateHeader("Expires",0);
    List<Campaign> campaigns = (List<Campaign>) request.getAttribute("campaigns");
    String adminName = (String) session.getAttribute("adminName");
    String successMsg = (String) session.getAttribute("successMsg");
    String errorMsg   = (String) session.getAttribute("errorMsg");
    if (successMsg!=null) session.removeAttribute("successMsg");
    if (errorMsg!=null)   session.removeAttribute("errorMsg");
%>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
    <title>Campaigns — Smart Marketing System</title>
    <link rel="stylesheet" href="<%= request.getContextPath() %>/css/style.css"/>
    <style>
        .modal-overlay{display:none;position:fixed;inset:0;background:rgba(0,0,0,.5);z-index:1000;align-items:center;justify-content:center;}
        .modal-overlay.open{display:flex;}
        .modal-box{background:#fff;border-radius:16px;padding:32px;width:90%;max-width:700px;max-height:90vh;overflow-y:auto;box-shadow:0 20px 60px rgba(0,0,0,.3);}
        .modal-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:20px;padding-bottom:14px;border-bottom:1px solid #e2e8f0;}
        .modal-close{background:none;border:none;font-size:1.6rem;cursor:pointer;color:#64748b;}
    </style>
</head>
<body>
<div class="wrapper">
    <aside class="sidebar">
        <div class="sidebar-brand"><h2>📊 Smart Marketing</h2><p>Admin: <%= adminName %></p></div>
        <ul class="sidebar-nav">
            <li><a href="dashboard.jsp"><span class="icon">🏠</span>Dashboard</a></li>
            <li><a href="CustomerServlet"><span class="icon">👥</span>Customers</a></li>
            <li><a href="CampaignServlet" class="active"><span class="icon">📣</span>Campaigns</a></li>
            <li><a href="EngagementServlet"><span class="icon">🔗</span>Engagement</a></li>
            <li><a href="LaunchCampaignServlet"><span class="icon">🚀</span>Launch Campaign</a></li>
        </ul>
        <div class="sidebar-footer"><a href="${pageContext.request.contextPath}/logout.jsp">🚪 Logout</a></div>
    </aside>

    <main class="main-content">
        <div class="page-header"><h1>📣 Campaign Management</h1><p>Create, edit, and manage campaigns.</p></div>
        <% if (successMsg!=null){%><div class="alert alert-success">✅ <%=successMsg%></div><%}%>
        <% if (errorMsg!=null){%><div class="alert alert-error">⚠️ <%=errorMsg%></div><%}%>

        <!-- Create Campaign -->
        <div class="card">
            <div class="card-header"><h3>➕ Create New Campaign</h3></div>
            <form action="${pageContext.request.contextPath}/CampaignServlet" method="post" onsubmit="return validateCamp(this)">
                <div class="form-grid">
                    <div class="form-group"><label>Campaign Name *</label>
                        <input type="text" name="campaignName" placeholder="e.g. Summer Sale 2025" required/></div>
                    <div class="form-group"><label>Type *</label>
                        <select name="campaignType" required>
                            <option value="">— Select —</option>
                            <option>Email</option><option>Social Media</option>
                            <option>SMS</option><option>Push Notification</option><option>Display Ads</option>
                        </select>
                    </div>
                    <div class="form-group"><label>Budget (₹) *</label>
                        <input type="number" name="budget" step="0.01" min="1" placeholder="50000" required/></div>
                    <div class="form-group"><label>Start Date *</label>
                        <input type="date" name="startDate" required/></div>
                    <div class="form-group"><label>End Date *</label>
                        <input type="date" name="endDate" required/></div>
                    <div class="form-group"><label>Status</label>
                        <select name="status">
                            <option value="Planned">Planned</option>
                            <option value="Active">Active</option>
                            <option value="Completed">Completed</option>
                        </select>
                    </div>
                    <div class="form-group" style="grid-column:1/-1;"><label>Description</label>
                        <textarea name="description" placeholder="Campaign description…"></textarea></div>
                </div>
                <button type="submit" class="btn btn-primary">🚀 Create Campaign</button>
            </form>
        </div>

        <!-- Campaign List -->
        <div class="card">
            <div class="card-header">
                <h3>📋 All Campaigns <%if(campaigns!=null){%>(<%=campaigns.size()%>)<%}%></h3>
                <input type="text" id="srch" placeholder="🔍 Search campaigns…" oninput="liveSearch()"
                       style="padding:7px 12px;border:1px solid #d1d5db;border-radius:7px;font-size:.88rem;min-width:200px;"/>
            </div>
            <div class="table-wrap">
                <table id="campTbl">
                    <thead><tr><th>#</th><th>Name</th><th>Type</th><th>Budget (₹)</th><th>Start</th><th>End</th><th>Status</th><th>Update</th><th>Actions</th></tr></thead>
                    <tbody>
                    <%if(campaigns==null||campaigns.isEmpty()){%>
                        <tr><td colspan="9" style="text-align:center;color:#94a3b8;padding:30px;">No campaigns found.</td></tr>
                    <%} else { int i=1; for(Campaign c:campaigns){
                        String sb="badge-planned";
                        if("Active".equals(c.getStatus()))    sb="badge-active";
                        if("Completed".equals(c.getStatus())) sb="badge-completed";
                    %>
                        <tr>
                            <td><%=i++%></td>
                            <td><strong><%=c.getCampaignName()%></strong></td>
                            <td><%=c.getCampaignType()%></td>
                            <td>₹<%=String.format("%,.2f",c.getBudget())%></td>
                            <td><%=c.getStartDate()%></td>
                            <td><%=c.getEndDate()%></td>
                            <td><span class="badge <%=sb%>"><%=c.getStatus()%></span></td>
                            <td>
                                <form action="${pageContext.request.contextPath}/CampaignServlet" method="get" class="inline-form">
                                    <input type="hidden" name="action" value="updateStatus"/>
                                    <input type="hidden" name="id" value="<%=c.getCampaignId()%>"/>
                                    <select name="status">
                                        <option <%="Planned".equals(c.getStatus())?"selected":""%>>Planned</option>
                                        <option <%="Active".equals(c.getStatus())?"selected":""%>>Active</option>
                                        <option <%="Completed".equals(c.getStatus())?"selected":""%>>Completed</option>
                                    </select>
                                    <button type="submit" class="btn btn-warning btn-sm">✔</button>
                                </form>
                            </td>
                            <td style="display:flex;gap:6px;">
                                <button type="button" class="btn btn-info btn-sm"
                                        data-id="<%=c.getCampaignId()%>"
                                        data-name="<%=esc(c.getCampaignName())%>"
                                        data-type="<%=esc(c.getCampaignType())%>"
                                        data-budget="<%=c.getBudget()%>"
                                        data-start="<%=c.getStartDate()%>"
                                        data-end="<%=c.getEndDate()%>"
                                        data-status="<%=esc(c.getStatus())%>"
                                        data-desc="<%=esc(c.getDescription())%>"
                                        onclick="openEdit(this)">✏️ Edit</button>
                                <a href="${pageContext.request.contextPath}/CampaignServlet?action=delete&id=<%=c.getCampaignId()%>"
                                   class="btn btn-danger btn-sm"
                                   onclick="return confirm('Are you sure you want to delete this campaign? All related engagements will also be deleted.')">🗑 Delete</a>
                            </td>
                        </tr>
                    <%}}%>
                    </tbody>
                </table>
            </div>
        </div>
    </main>
</div>

<!-- Edit Campaign Modal -->
<div class="modal-overlay" id="editModal">
    <div class="modal-box">
        <div class="modal-header">
            <h3>✏️ Edit Campaign</h3>
            <button class="modal-close" onclick="closeEdit()">×</button>
        </div>
        <form action="${pageContext.request.contextPath}/CampaignServlet" method="post" onsubmit="return validateCamp(this)">
            <input type="hidden" name="action" value="update"/>
            <input type="hidden" name="campaignId" id="eId"/>
            <div class="form-grid">
                <div class="form-group"><label>Campaign Name *</label>
                    <input type="text" name="campaignName" id="eName" required/></div>
                <div class="form-group"><label>Type *</label>
                    <select name="campaignType" id="eType" required>
                        <option>Email</option><option>Social Media</option>
                        <option>SMS</option><option>Push Notification</option><option>Display Ads</option>
                    </select>
                </div>
                <div class="form-group"><label>Budget (₹) *</label>
                    <input type="number" name="budget" id="eBudget" step="0.01" min="1" required/></div>
                <div class="form-group"><label>Start Date *</label>
                    <input type="date" name="startDate" id="eStart" required/></div>
                <div class="form-group"><label>End Date *</label>
                    <input type="date" name="endDate" id="eEnd" required/></div>
                <div class="form-group"><label>Status</label>
                    <select name="status" id="eStatus">
                        <option>Planned</option><option>Active</option><option>Completed</option>
                    </select>
                </div>
                <div class="form-group" style="grid-column:1/-1;"><label>Description</label>
                    <textarea name="description" id="eDesc"></textarea></div>
            </div>
            <div style="display:flex;gap:10px;margin-top:4px;">
                <button type="submit" class="btn btn-primary">💾 Save Changes</button>
                <button type="button" class="btn btn-outline" onclick="closeEdit()">Cancel</button>
            </div>
        </form>
    </div>
</div>

<script>
function openEdit(btn){
    document.getElementById('eId').value=btn.dataset.id||'';
    document.getElementById('eName').value=btn.dataset.name||'';
    document.getElementById('eType').value=btn.dataset.type||'Email';
    document.getElementById('eBudget').value=btn.dataset.budget||'';
    document.getElementById('eStart').value=btn.dataset.start||'';
    document.getElementById('eEnd').value=btn.dataset.end||'';
    document.getElementById('eStatus').value=btn.dataset.status||'Planned';
    document.getElementById('eDesc').value=btn.dataset.desc||'';
    document.getElementById('editModal').classList.add('open');
}
function closeEdit(){ document.getElementById('editModal').classList.remove('open'); }
document.getElementById('editModal').addEventListener('click',function(e){ if(e.target===this) closeEdit(); });

function liveSearch(){
    var q=document.getElementById('srch').value.toLowerCase();
    document.querySelectorAll('#campTbl tbody tr').forEach(function(r){
        r.style.display=r.textContent.toLowerCase().includes(q)?'':'none';
    });
}
function validateCamp(form){
    var name=form.querySelector('[name=campaignName]').value.trim();
    var budget=parseFloat(form.querySelector('[name=budget]').value);
    var s=form.querySelector('[name=startDate]').value;
    var e=form.querySelector('[name=endDate]').value;
    if(!name){alert('Campaign name required.');return false;}
    if(isNaN(budget)||budget<=0){alert('Budget must be greater than 0.');return false;}
    if(!s||!e){alert('Start and end dates are required.');return false;}
    if(new Date(e)<new Date(s)){alert('End date must be on or after start date.');return false;}
    return true;
}
</script>
</body>
</html>
