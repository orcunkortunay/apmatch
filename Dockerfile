FROM python:3.13-slim
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src src
RUN pip install --no-cache-dir . \
 && useradd --uid 10001 --create-home apmatch \
 && install -d -o apmatch /app/var
COPY companies companies
USER apmatch
VOLUME /app/var
EXPOSE 8000
HEALTHCHECK --start-period=20s CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/login')"]
ENTRYPOINT ["apmatch"]
CMD ["serve", "--host", "0.0.0.0"]
