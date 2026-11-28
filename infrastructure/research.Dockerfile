FROM python:3.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev clang clang-tidy cppcheck binutils-arm-none-eabi llvm lld qemu-system-arm openssl ca-certificates curl && rm -rf /var/lib/apt/lists/* && useradd --no-create-home --uid 10001 researcher
RUN curl --fail --location --proto '=https' https://monocypher.org/download/monocypher-4.0.3.tar.gz -o /opt/monocypher.tar.gz
WORKDIR /srv/sentinel
COPY firmware_lab firmware_lab
COPY security security
COPY samples samples
COPY scripts/research_run.py scripts/research_run.py
USER 10001:10001
CMD ["python","-m","scripts.research_run"]
