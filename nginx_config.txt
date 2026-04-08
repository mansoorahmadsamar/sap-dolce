server {
    listen 80;
    server_name sap.dolcefood.com;

    # Redirect all HTTP to HTTPS
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    server_name sap.dolcefood.com;

    ssl_certificate     /etc/letsencrypt/live/sap.dolcefood.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/sap.dolcefood.com/privkey.pem;

    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    location /ControlCenter/ {
        proxy_pass https://172.31.91.202:40000/ControlCenter/;
        proxy_set_header Host $host;
        proxy_ssl_verify off;
    }

    location /auth/ {
        proxy_pass https://172.31.91.202:40020/auth/;
        proxy_set_header Host $host;
        proxy_ssl_verify off;
    }

    location / {
        proxy_pass https://172.31.91.202:40000;
        proxy_set_header Host $host;
        proxy_ssl_verify off;
    }
}
