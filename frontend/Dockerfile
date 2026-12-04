
# Use a lightweight Nginx image
FROM nginx:alpine

# Remove the default website files
RUN rm -rf /usr/share/nginx/html/*

# Copy frontend application files
COPY index.html /usr/share/nginx/html/
COPY style.css /usr/share/nginx/html/
COPY script.js /usr/share/nginx/html/

# Copy custom Nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Document the Nginx port
EXPOSE 80

# Start Nginx
CMD ["nginx", "-g", "daemon off;"]
