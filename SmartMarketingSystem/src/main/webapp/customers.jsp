<%@ page language="java" contentType="text/html; charset=UTF-8" pageEncoding="UTF-8"
         import="com.smartmarketing.model.Customer,java.util.List" %>
<%!
    private String esc(String s) {
        if (s == null) return "";
        return s.replace("&", "&amp;").replace("\"", "&quot;").replace("<", "&lt;").replace(">", "&gt;");
    }
%>
<%
    response.setHeader("Cache-Control","no-cache, no-store, must-revalidate");
    response.setHeader("Pragma","no-cache"); response.setDateHeader("Expires",0);
    List<Customer> customers = (List<Customer>) request.getAttribute("customers");
    String filter  = (String) request.getAttribute("filter");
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
    <title>Customers — Smart Marketing System</title>
    <link rel="stylesheet" href="<%= request.getContextPath() %>/css/style.css"/>
    <style>
        .modal-overlay{display:none;position:fixed;inset:0;background:rgba(0,0,0,.5);z-index:1000;align-items:center;justify-content:center;}
        .modal-overlay.open{display:flex;}
        .modal-box{background:#fff;border-radius:16px;padding:32px;width:90%;max-width:600px;max-height:90vh;overflow-y:auto;box-shadow:0 20px 60px rgba(0,0,0,.3);}
        .modal-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:20px;padding-bottom:14px;border-bottom:1px solid #e2e8f0;}
        .modal-close{background:none;border:none;font-size:1.6rem;cursor:pointer;color:#64748b;line-height:1;}
    </style>
</head>
<body>
<div class="wrapper">
    <aside class="sidebar">
        <div class="sidebar-brand"><h2>📊 Smart Marketing</h2><p>Admin: <%= adminName %></p></div>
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
        <div class="page-header"><h1>👥 Customer Management</h1><p>Add, edit, and manage customers.</p></div>

        <% if (successMsg!=null){%><div class="alert alert-success">✅ <%= successMsg %></div><%}%>
        <% if (errorMsg!=null){%><div class="alert alert-error">⚠️ <%= errorMsg %></div><%}%>

        <!-- Add Customer -->
        <div class="card">
            <div class="card-header"><h3>➕ Add New Customer</h3></div>
            <form action="${pageContext.request.contextPath}/CustomerServlet" method="post" onsubmit="return validateCust(this)">
                <div class="form-grid">
                    <div class="form-group"><label>Customer Name *</label>
                        <input type="text" name="customerName" placeholder="e.g. John Doe" required/></div>
                    <div class="form-group"><label>Email *</label>
                        <input type="email" name="email" placeholder="john@example.com" required/></div>
                    <div class="form-group"><label>Phone (10 digits)</label>
                        <input type="text" name="phone" placeholder="9876543210" maxlength="10" pattern="[0-9]{10}"/></div>
                    <div class="form-group"><label>City</label>
                        <input type="text" name="city" placeholder="Mumbai"/></div>
                    <div class="form-group"><label>Type *</label>
                        <select name="customerType" required>
                            <option value="Regular">Regular</option>
                            <option value="Premium">Premium</option>
                            <option value="New">New</option>
                        </select>
                    </div>
                </div>
                <button type="submit" class="btn btn-primary">➕ Add Customer</button>
            </form>
        </div>

        <!-- Customer List -->
        <div class="card">
            <div class="card-header">
                <h3>📋 Customers <% if(customers!=null){%>(<%= customers.size() %>)<% } %></h3>
                <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;">
                    <form action="${pageContext.request.contextPath}/CustomerServlet" method="get" style="display:flex;gap:8px;">
                        <select name="filter" onchange="this.form.submit()">
                            <option value="" <%=(filter==null||filter.isEmpty())?"selected":""%>>All Types</option>
                            <option value="Regular" <%="Regular".equals(filter)?"selected":""%>>Regular</option>
                            <option value="Premium" <%="Premium".equals(filter)?"selected":""%>>Premium</option>
                            <option value="New"     <%="New".equals(filter)?"selected":""%>>New</option>
                        </select>
                    </form>
                    <input type="text" id="srch" placeholder="🔍 Search…" oninput="liveSearch()"
                           style="padding:7px 12px;border:1px solid #d1d5db;border-radius:7px;font-size:.88rem;min-width:200px;"/>
                </div>
            </div>
            <div class="table-wrap">
                <table id="cTbl">
                    <thead><tr><th>#</th><th>Name</th><th>Email</th><th>Phone</th><th>City</th><th>Type</th><th>Joined</th><th>Actions</th></tr></thead>
                    <tbody>
                    <% if(customers==null||customers.isEmpty()){%>
                        <tr><td colspan="8" style="text-align:center;color:#94a3b8;padding:30px;">No customers found.</td></tr>
                    <%} else { int i=1; for(Customer c:customers){
                        String tb="Regular".equals(c.getCustomerType())?"badge-regular":"Premium".equals(c.getCustomerType())?"badge-premium":"badge-new";
                    %>
                        <tr>
                            <td><%=i++%></td>
                            <td><a href="customer_profile.jsp?customerId=<%= c.getCustomerId() %>"
                                   style="color:#2563eb;font-weight:600;text-decoration:none;"
                                   title="View Journey"><%=c.getCustomerName()%></a></td>
                            <td><%=c.getEmail()%></td>
                            <td><%=c.getPhone()!=null?c.getPhone():"—"%></td>
                            <td><%=c.getCity()!=null?c.getCity():"—"%></td>
                            <td><span class="badge <%=tb%>"><%=c.getCustomerType()%></span></td>
                            <td><%=c.getCreatedAt()!=null?new java.text.SimpleDateFormat("dd MMM yyyy").format(c.getCreatedAt()):"—"%></td>
                            <td style="display:flex;gap:6px;">
                                <button type="button" class="btn btn-info btn-sm"
                                        data-id="<%=c.getCustomerId()%>"
                                        data-name="<%=esc(c.getCustomerName())%>"
                                        data-email="<%=esc(c.getEmail())%>"
                                        data-phone="<%=esc(c.getPhone())%>"
                                        data-city="<%=esc(c.getCity())%>"
                                        data-type="<%=esc(c.getCustomerType())%>"
                                        onclick="openEdit(this)">✏️ Edit</button>
                                <a href="${pageContext.request.contextPath}/CustomerServlet?action=delete&id=<%=c.getCustomerId()%>"
                                   class="btn btn-danger btn-sm"
                                   onclick="return confirm('Are you sure you want to delete this customer record?')">🗑 Delete</a>
                            </td>
                        </tr>
                    <%}}%>
                    </tbody>
                </table>
            </div>
        </div>
    </main>
</div>

<!-- Edit Modal -->
<div class="modal-overlay" id="editModal">
    <div class="modal-box">
        <div class="modal-header">
            <h3>✏️ Edit Customer</h3>
            <button class="modal-close" onclick="closeEdit()">×</button>
        </div>
        <form action="${pageContext.request.contextPath}/CustomerServlet" method="post" onsubmit="return validateCust(this)">
            <input type="hidden" name="action" value="update"/>
            <input type="hidden" name="customerId" id="eId"/>
            <div class="form-grid">
                <div class="form-group"><label>Customer Name *</label>
                    <input type="text" name="customerName" id="eName" required/></div>
                <div class="form-group"><label>Email *</label>
                    <input type="email" name="email" id="eEmail" required/></div>
                <div class="form-group"><label>Phone (10 digits)</label>
                    <input type="text" name="phone" id="ePhone" maxlength="10"/></div>
                <div class="form-group"><label>City</label>
                    <input type="text" name="city" id="eCity"/></div>
                <div class="form-group"><label>Type *</label>
                    <select name="customerType" id="eType" required>
                        <option value="Regular">Regular</option>
                        <option value="Premium">Premium</option>
                        <option value="New">New</option>
                    </select>
                </div>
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
    document.getElementById('eEmail').value=btn.dataset.email||'';
    document.getElementById('ePhone').value=btn.dataset.phone||'';
    document.getElementById('eCity').value=btn.dataset.city||'';
    document.getElementById('eType').value=btn.dataset.type||'Regular';
    document.getElementById('editModal').classList.add('open');
}
function closeEdit(){ document.getElementById('editModal').classList.remove('open'); }
document.getElementById('editModal').addEventListener('click',function(e){ if(e.target===this) closeEdit(); });

function liveSearch(){
    var q=document.getElementById('srch').value.toLowerCase();
    document.querySelectorAll('#cTbl tbody tr').forEach(function(r){
        r.style.display=r.textContent.toLowerCase().includes(q)?'':'none';
    });
}
function validateCust(form){
    var name=form.querySelector('[name=customerName]').value.trim();
    var email=form.querySelector('[name=email]').value.trim();
    var phone=form.querySelector('[name=phone]').value.trim();
    if(!name){alert('Name required.');return false;}
    if(!email){alert('Email required.');return false;}
    if(!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)){alert('Invalid email.');return false;}
    if(phone&&!/^[0-9]{10}$/.test(phone)){alert('Phone must be 10 digits.');return false;}
    return true;
}
</script>
</body>
</html>
