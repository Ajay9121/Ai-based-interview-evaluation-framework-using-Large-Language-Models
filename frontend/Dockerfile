FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
ARG REACT_APP_API_URL=https://ai-based-interview-evaluation-framework.onrender.com
ARG REACT_APP_PYTHON_URL=https://ai-based-interview-evaluation-framework-vpzd.onrender.com
ENV REACT_APP_API_URL=$REACT_APP_API_URL
ENV REACT_APP_PYTHON_URL=$REACT_APP_PYTHON_URL

RUN npm run build
RUN npm install -g serve
EXPOSE 3000
CMD ["sh", "-c", "serve -s build -l ${PORT:-3000}"]
