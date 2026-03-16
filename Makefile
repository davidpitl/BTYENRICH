# Variables dinámicas obtenidas de Git y entorno
GCP_REGION ?= europe-southwest1
GCP_PROJECT ?= des-${SYSTEM}
TAG ?= $(shell git describe --tags --exact-match 2>/dev/null || git rev-parse --abbrev-ref HEAD)
SYSTEM ?= $(shell git remote get-url origin | sed -n 's/.*\/desarrollo\/\([^\/]*\)\/.*/\1/p')
APP_NAME ?= $(shell git remote get-url origin | sed 's/.*\///' | sed 's/\.git$$//' | tr '[:upper:]' '[:lower:]')

test-variables:
	@echo "GCP_REGION: ${GCP_REGION}"
	@echo "GCP_PROJECT: ${GCP_PROJECT}"
	@echo "TAG: ${TAG}"
	@echo "SYSTEM: ${SYSTEM}"
	@echo "APP_NAME: ${APP_NAME}"
login:
	gcloud auth login

app-login:
	gcloud auth application-default login

# Targets específicos por entorno
des-build:
	$(MAKE) build GCP_PROJECT=des-${SYSTEM}

pre-build:
	$(MAKE) build GCP_PROJECT=pre-${SYSTEM}

pro-build:
	$(MAKE) build GCP_PROJECT=pro-${SYSTEM}

build:
	gcloud config set project ${GCP_PROJECT}
	gcloud auth application-default set-quota-project ${GCP_PROJECT}
	gcloud builds submit \
  		--config=cloudbuild.yaml \
  		--substitutions=_REGION=${GCP_REGION},_REPO=${SYSTEM}-ar,_IMAGE=${APP_NAME},_TAG=${TAG}

docker-build:
	docker build -t ${GCP_REGION}-docker.pkg.dev/${GCP_PROJECT}/${SYSTEM}-ar/${APP_NAME}:${TAG} .

docker-push:
	docker push ${GCP_REGION}-docker.pkg.dev/${GCP_PROJECT}/${SYSTEM}-ar/${APP_NAME}:${TAG}

docker-run:
	docker run -p 8000:8000 ${GCP_REGION}-docker.pkg.dev/${GCP_PROJECT}/${SYSTEM}-ar/${APP_NAME}:${TAG}

tag:
	@echo "🚀 Creando nuevo tag..."
	@echo "Tipos de bump disponibles:"
	@echo "  1) major - Cambio importante (ej: 1.0.0 → 2.0.0)"
	@echo "  2) minor - Nueva funcionalidad (ej: 1.0.0 → 1.1.0)"
	@echo "  3) patch - Corrección de bug (ej: 1.0.0 → 1.0.1)"
	@echo ""
	@read -p "Selecciona el tipo de bump (1/2/3): " bump_type; \
	case $$bump_type in \
		1) bump="major";; \
		2) bump="minor";; \
		3) bump="patch";; \
		*) echo "❌ Opción inválida. Usando 'patch' por defecto."; bump="patch";; \
	esac; \
	echo "📝 Bump seleccionado: $$bump"; \
	read -p "¿Quieres continuar? (y/N): " confirm; \
	if [ "$$confirm" = "y" ] || [ "$$confirm" = "Y" ]; then \
		echo "🏷️  Creando tag con bump $$bump..."; \
		git tag -l | grep -E "^v[0-9]+\.[0-9]+\.[0-9]+$$" | sort -V | tail -1 > /tmp/last_tag.txt; \
		if [ -s /tmp/last_tag.txt ]; then \
			last_tag=$$(cat /tmp/last_tag.txt); \
			echo "📋 Último tag: $$last_tag"; \
			new_tag=$$(echo $$last_tag | sed 's/^v//' | awk -F. -v bump="$$bump" '{ \
				if (bump == "major") printf "v%02d.%02d.%02d", $$1+1, 0, 0; \
				else if (bump == "minor") printf "v%02d.%02d.%02d", $$1, $$2+1, 0; \
				else printf "v%02d.%02d.%02d", $$1, $$2, $$3+1; \
			}'); \
		else \
			new_tag="v01.00.00"; \
		fi; \
		echo "🏷️  Nuevo tag: $$new_tag"; \
		read -p "¿Confirmar creación del tag $$new_tag? (y/N): " final_confirm; \
		if [ "$$final_confirm" = "y" ] || [ "$$final_confirm" = "Y" ]; then \
			git tag $$new_tag; \
			git push origin $$new_tag; \
			echo "✅ Tag $$new_tag creado y subido exitosamente"; \
			git checkout $$new_tag; \
		else \
			echo "❌ Operación cancelada"; \
		fi; \
	else \
		echo "❌ Operación cancelada"; \
	fi; \
	rm -f /tmp/last_tag.txt
