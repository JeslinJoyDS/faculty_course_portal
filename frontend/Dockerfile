# Use a lightweight Nginx image
FROM nginx:alpine

# Remove the default website files
RUN rm -rf /usr/share/nginx/html/*

# Copy frontend application files
COPY index.html style.css script.js /usr/share/nginx/html/

# Copy custom Nginx configuration (static files + /api reverse proxy)
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Document the Nginx port
EXPOSE 80

# Docker marks the container "healthy" when Nginx answers
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD wget -q -O /dev/null http://127.0.0.1/nginx-health || exit 1

# Start Nginx
CMD ["nginx", "-g", "daemon off;"]
