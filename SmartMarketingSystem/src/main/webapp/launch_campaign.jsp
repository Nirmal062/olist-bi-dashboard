<%@ page language="java" contentType="text/html; charset=UTF-8" pageEncoding="UTF-8"
         import="com.smartmarketing.model.*,java.util.List" %>
<%
    response.setHeader("Cache-Control","no-cache, no-store, must-revalidate");
    response.setHeader("Pragma","no-cache"); response.setDateHeader("Expires",0);
    List<Campaign> activeCampaigns = (List<Campaign>) request.getAttribute("activeCampaigns");
    List<String>   cities          = (List<String>)   request.getAttribute("cities");
    String adminName  = (String) session.getAttribute("adminName");
    String successMsg = (String) session.getAttribute("successMsg");
    String errorMsg   = (String) session.getAttribute("errorMsg");
    if (successMsg!=null) session.removeAttribute("successMsg");
    if (errorMsg!=null)   session.removeAttribute("errorMsg");
%>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
    <title>Launch Campaign — Smart Marketing System</title>
    <link rel="stylesheet" href="<%= request.getContextPath() %>/css/style.css"/>
    <style>
        .launch-grid { display:grid; grid-template-columns:1fr 1fr; gap:24px; }
        .phone-frame {
            background:#1e293b; border-radius:36px; padding:12px;
            box-shadow:0 20px 60px rgba(0,0,0,.3); max-width:300px; margin:0 auto;
        }
        .phone-screen {
            background:#fff; border-radius:28px; min-height:360px;
            overflow:hidden; padding:0;
        }
        .phone-status { background:#2563eb; color:#fff; font-size:.7rem;
                        padding:8px 16px; display:flex; justify-content:space-between; }
        .sms-bubble   { background:#e9f5fe; border-radius:0 16px 16px 16px;
                        margin:16px; padding:14px; font-size:.82rem; color:#1e293b;
                        border:1px solid #bae6fd; }
        .sms-header   { font-weight:700; color:#2563eb; font-size:.8rem; margin-bottom:8px; }
        .promo-box    { background:#fef3c7; border:1px dashed #f59e0b; border-radius:8px;
                        padding:8px 12px; margin-top:10px; text-align:center;
                        font-weight:700; color:#92400e; letter-spacing:.08em; font-size:.9rem; }
        .generate-btn { background:linear-gradient(135deg,#2563eb,#7c3aed); color:#fff;
                        border:none; border-radius:7px; padding:8px 14px; font-size:.82rem;
                        font-weight:600; cursor:pointer; margin-left:8px; }
        .generate-btn:hover { opacity:.9; }
        .target-info  { background:#f0fdf4; border:1px solid #bbf7d0; border-radius:8px;
                        padding:12px 16px; display:flex; align-items:center; gap:10px;
                        margin-bottom:16px; }
        @media(max-width:800px){ .launch-grid{ grid-template-columns:1fr; } }
    </style>
</head>
<body>
<div class="wrapper">
    <aside class="sidebar">
        <div class="sidebar-brand"><h2>📊 Smart Marketing</h2><p>Admin: <%=adminName%></p></div>
        <ul class="sidebar-nav">
            <li><a href="dashboard.jsp"><span class="icon">🏠</span>Dashboard</a></li>
            <li><a href="CustomerServlet"><span class="icon">👥</span>Customers</a></li>
            <li><a href="CampaignServlet"><span class="icon">📣</span>Campaigns</a></li>
            <li><a href="EngagementServlet"><span class="icon">🔗</span>Engagement</a></li>
            <li><a href="LaunchCampaignServlet" class="active"><span class="icon">🚀</span>Launch Campaign</a></li>
        </ul>
        <div class="sidebar-footer"><a href="${pageContext.request.contextPath}/logout.jsp">🚪 Logout</a></div>
    </aside>

    <main class="main-content">
        <div class="page-header"><h1>🚀 Launch Campaign</h1><p>Target your audience and send bulk offers.</p></div>

        <%if(successMsg!=null){%><div class="alert alert-success" style="font-size:1rem;"><%=successMsg%></div><%}%>
        <%if(errorMsg!=null){%><div class="alert alert-error">⚠️ <%=errorMsg%></div><%}%>

        <%if(activeCampaigns!=null&&activeCampaigns.isEmpty()){%>
        <div class="alert alert-info">ℹ️ No Active campaigns found. Please set a campaign status to <strong>Active</strong> first.</div>
        <%}%>

        <div class="launch-grid">
            <!-- Left: Config Form -->
            <div class="card">
                <div class="card-header"><h3>⚙️ Configure Launch</h3></div>
                <form action="${pageContext.request.contextPath}/LaunchCampaignServlet" method="post"
                      onsubmit="return confirm('Launch this campaign to all matching customers?')">

                    <div class="form-group" style="margin-bottom:16px;">
                        <label for="campaignId">Active Campaign *</label>
                        <select id="campaignId" name="campaignId" required onchange="updatePreview()">
                            <option value="">— Select Active Campaign —</option>
                            <%if(activeCampaigns!=null) for(Campaign c:activeCampaigns){%>
                            <option value="<%=c.getCampaignId()%>" data-name="<%=c.getCampaignName()%>" data-type="<%=c.getCampaignType()%>">
                                <%=c.getCampaignName()%> (<%=c.getCampaignType()%>)
                            </option>
                            <%}%>
                        </select>
                    </div>

                    <div class="form-group" style="margin-bottom:16px;">
                        <label for="audienceType">Audience Type</label>
                        <select id="audienceType" name="audienceType" onchange="updatePreview()">
                            <option value="">All Types</option>
                            <option value="Premium">Premium</option>
                            <option value="Regular">Regular</option>
                            <option value="New">New</option>
                        </select>
                    </div>

                    <div class="form-group" style="margin-bottom:16px;">
                        <label for="city">Filter by City</label>
                        <select id="city" name="city" onchange="updatePreview()">
                            <option value="">All Cities</option>
                            <%if(cities!=null) for(String city:cities){%>
                            <option value="<%=city%>"><%=city%></option>
                            <%}%>
                        </select>
                    </div>

                    <div class="form-group" style="margin-bottom:20px;">
                        <label for="promoCode">Promo Code</label>
                        <div style="display:flex;align-items:center;">
                            <input type="text" id="promoCode" name="promoCode"
                                   placeholder="e.g. SAVE20" style="flex:1;text-transform:uppercase;"
                                   oninput="updatePreview()"/>
                            <button type="button" class="generate-btn" onclick="generateCode()">⚡ Generate</button>
                        </div>
                    </div>

                    <div id="targetInfo" class="target-info" style="display:none;">
                        <span style="font-size:1.5rem;">🎯</span>
                        <div>
                            <div style="font-weight:700;color:#15803d;">Campaign Ready to Launch</div>
                            <div style="font-size:.82rem;color:#64748b;" id="targetDesc">Configure filters above</div>
                        </div>
                    </div>

                    <button type="submit" class="btn btn-primary" style="width:100%;justify-content:center;padding:13px;font-size:1rem;">
                        🚀 Launch &amp; Send Offer
                    </button>
                </form>
            </div>

            <!-- Right: Live Preview -->
            <div class="card">
                <div class="card-header"><h3>📱 Live Message Preview</h3></div>
                <div style="display:flex;justify-content:center;padding:10px 0;">
                    <div class="phone-frame">
                        <div class="phone-screen">
                            <div class="phone-status">
                                <span>Smart Marketing</span><span>12:00</span>
                            </div>
                            <div style="padding:4px;">
                                <div class="sms-bubble">
                                    <div class="sms-header" id="prevCampaign">📣 Smart Marketing</div>
                                    <div id="prevMsg">Dear Customer,<br/><br/>We have a special offer just for you from <strong id="prevCampName">our latest campaign</strong>!<br/><br/>Don't miss out on this exclusive deal.</div>
                                    <div class="promo-box" id="prevPromo" style="display:none;"></div>
                                    <div style="margin-top:10px;color:#64748b;font-size:.72rem;">Reply STOP to unsubscribe</div>
                                </div>
                                <div style="text-align:center;padding:8px;font-size:.7rem;color:#94a3b8;">
                                    <span id="prevAudience">All Customers</span> • <span id="prevCity">All Cities</span>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                <div style="text-align:center;margin-top:12px;color:#64748b;font-size:.8rem;">
                    ℹ️ This preview shows how the message appears to recipients.<br/>
                    Records will be logged in the Engagement table with type <strong>Sent</strong>.
                </div>
            </div>
        </div>
    </main>
</div>

<script>
var PROMOS = ['SAVE20','DEAL50','OFF30','MEGA25','VIP15','FLAT40','GRAB10','HOT35'];
function generateCode(){
    var code = PROMOS[Math.floor(Math.random()*PROMOS.length)] + Math.floor(Math.random()*90+10);
    document.getElementById('promoCode').value = code;
    updatePreview();
}

function updatePreview(){
    var sel = document.getElementById('campaignId');
    var opt = sel.options[sel.selectedIndex];
    var campName = opt && opt.dataset.name ? opt.dataset.name : 'our latest campaign';
    var campType = opt && opt.dataset.type ? opt.dataset.type : '';
    var promo    = document.getElementById('promoCode').value.toUpperCase().trim();
    var audience = document.getElementById('audienceType').value || 'All Customers';
    var city     = document.getElementById('city').value || 'All Cities';

    document.getElementById('prevCampName').textContent = campName;
    document.getElementById('prevCampaign').textContent = '📣 ' + (campType||'Smart Marketing');
    document.getElementById('prevAudience').textContent = audience;
    document.getElementById('prevCity').textContent     = city;

    if(promo){
        document.getElementById('prevPromo').textContent = '🎁 Use Code: ' + promo;
        document.getElementById('prevPromo').style.display = 'block';
    } else {
        document.getElementById('prevPromo').style.display = 'none';
    }

    if(opt && opt.value){
        document.getElementById('targetInfo').style.display = 'flex';
        document.getElementById('targetDesc').textContent =
            campName + ' → ' + audience + (city!=='All Cities'?' · '+city:'');
    }
}
</script>
</body>
</html>

