# Base Python image
FROM python:3.14

# Set the working directory inside the container
WORKDIR /usr/src/app

# Copy application files into the container
COPY . .

WORKDIR /usr/src/app

RUN apt-get update && apt-get -y upgrade

# Install artiq_rs_fpc1500 module
RUN pip install .

ENV PYTHONUNBUFFERED=1

# Specify the default command to run the service
#CMD ["python", "artiq_rs_fpc1500/aqctl_artiq_rs_fpc1500.py", "--simulation"]
CMD ["pytest", "artiq_rs_fpc1500/test_artiq_rs_fpc1500.py"]
