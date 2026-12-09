package com.smartmarketing.filter;

import jakarta.servlet.*;
import jakarta.servlet.annotation.WebFilter;
import jakarta.servlet.http.*;
import java.io.IOException;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;

/**
 * AuthFilter — protects all URLs except explicitly public ones.
 * Uses "/*" pattern + an exclusion set so register.jsp, login.jsp,
 * CSS, and error pages are always freely accessible.
 */
@WebFilter("/*")
public class AuthFilter implements Filter {

    /** Exact context-relative paths that require NO authentication. */
    private static final Set<String> PUBLIC_PATHS = new HashSet<>(Arrays.asList(
        "/login.jsp",
        "/logout.jsp",
        "/register.jsp",
        "/LoginServlet",
        "/RegisterServlet",
        "/LogoutServlet",
        "/error.jsp"
    ));

    @Override
    public void doFilter(ServletRequest req, ServletResponse res, FilterChain chain)
            throws IOException, ServletException {

        HttpServletRequest  request  = (HttpServletRequest)  req;
        HttpServletResponse response = (HttpServletResponse) res;

        String contextPath = request.getContextPath();
        String requestUri  = request.getRequestURI();

        // Strip context path to get the path relative to the web app root
        String path = requestUri.substring(contextPath.length());

        // ── Allow public paths unconditionally ───────────────────────────────
        if (PUBLIC_PATHS.contains(path)
                || path.startsWith("/css/")
                || path.startsWith("/js/")
                || path.startsWith("/images/")) {
            chain.doFilter(req, res);
            return;
        }

        // ── Check authentication for all other paths ──────────────────────────
        HttpSession session  = request.getSession(false);
        boolean     loggedIn = (session != null && session.getAttribute("admin") != null);

        if (!loggedIn) {
            response.sendRedirect(contextPath + "/login.jsp");
            return;
        }

        // Set no-cache headers on all protected responses
        response.setHeader("Cache-Control", "no-cache, no-store, must-revalidate");
        response.setHeader("Pragma",        "no-cache");
        response.setDateHeader("Expires",   0);

        chain.doFilter(req, res);
    }

    @Override public void init(FilterConfig fc) {}
    @Override public void destroy() {}
}
