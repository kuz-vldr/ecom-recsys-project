FROM python:3.10
LABEL author='kuz-vldr'
COPY . ./ecom_service
WORKDIR ecom_service
RUN pip3 install --no-cache-dir -r requirements.txt
EXPOSE 8000
CMD ["uvicorn", "src.recsys_service.app:app", "--host", "0.0.0.0", "--port", "8000"]

