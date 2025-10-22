FROM ubuntu:22.04

RUN apt-get update
RUN apt-get install -y python3
# Install network diagnostic tools (not necessary for the project)
RUN apt-get install -y netcat iputils-ping dnsutils

# Set working directory
WORKDIR /app

# Copy the program
COPY proj1.py .
RUN cp proj1.py proj1 && chmod +x proj1

# Use unbuffered output for real-time logs
ENV PYTHONUNBUFFERED=1

# Default command (can be overridden by docker-compose)
ENTRYPOINT ["python3", "proj1"]