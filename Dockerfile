FROM python:alpine
WORKDIR /corpus
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python", "run.py"]