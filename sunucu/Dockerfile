FROM node:22-alpine
WORKDIR /app
COPY tanistirma.js ./
COPY public ./public
USER node
EXPOSE 8170
ENV NODE_ENV=production PORT=8170 HOST=0.0.0.0
CMD ["node", "tanistirma.js"]
