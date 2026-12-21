# SecurePay DevOps: Study Notes

Ye notes SecurePay project ke DevOps hisse ko samajhne aur yaad karne ke liye hain. Har tool ke saath uska kaam, aur uske commands hain.

> Dhyan: koi bhi password, secret key ya kubeconfig kahin paste ya commit mat karna.

---

## Part 1: Project localhost par kaise chalate hain

Localhost ka matlab hai app tumhari apni machine par chalti hai (`http://localhost:8000`), kisi server ya cluster par nahi. Ye sabse simple tareeka hai, aur isme Docker ya Kubernetes ki zaroorat nahi.

### Tareeka A: `run_local.bat` (Windows PowerShell, sabse aasaan)

```powershell
cd C:\Users\Saarvi\Desktop\SecurePay\SecurePay
.\run_local.bat
```

Ye debug mode on karta hai, SQLite database use karta hai, email verification band rakhta hai aur port 8000 par server chalata hai. Band karne ke liye us terminal mein `Ctrl+C`.

### Tareeka B: haath se, step by step

```powershell
cd C:\Users\Saarvi\Desktop\SecurePay\SecurePay
$env:DJANGO_DEBUG="true"
$env:DB_ENGINE="sqlite"
$env:DJANGO_SECRET_KEY="local-preview-key-not-secret-0123456789abcdef"
$env:REQUIRE_EMAIL_VERIFICATION="false"
$env:DJANGO_ALLOWED_HOSTS="localhost,127.0.0.1"
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py runserver 8000 --noreload
```

Har line ka matlab:

| Cheez | Kaam |
| --- | --- |
| `venv` | Python ka alag environment, jisme project ki libraries install hain |
| `DJANGO_DEBUG=true` | Errors detail mein dikhata hai (sirf local ke liye) |
| `DB_ENGINE=sqlite` | Ek simple file wala database (`db.sqlite3`), alag server nahi chahiye |
| `DJANGO_SECRET_KEY` | Django ki secret key. Ye sirf local ke liye dummy hai, asli deploy mein kabhi use nahi karte |
| `migrate` | Database ki tables banata hai |
| `runserver 8000` | Server port 8000 par chalata hai |
| `--noreload` | Code badalne par apne aap restart nahi hota, to template badalne par server dobara chalana padta hai |

Phir browser mein `http://localhost:8000` kholo.

### Tareeka C: Docker Compose se poora stack (web, database, Redis, Celery)

```bash
docker compose up --build -d
docker compose ps
docker compose logs --tail=100 web celery-worker celery-beat
docker compose down
```

Pehle `.env` file `.env.example` se banao aur usme apni private values daalo. `DJANGO_SECRET_KEY` aur `DB_PASSWORD` zaroori hain.

`docker compose down -v` kabhi mat chalana jab tak data mitana na ho. `-v` database ka data bhi delete kar deta hai.

### Demo users

`client.aarav`, `client.meera`, `dev.riya`, `design.kabir`, `write.zoya`, `staff.reviewer` (email mein `@securepay.demo`). Password `scripts/seed_demo.py` mein `DEMO_PASSWORD` par hai.

---

## Part 2: Tools ka map (kaun sa tool kya karta hai)

```
Code (Windows Desktop) --git push--> GitHub --> (GitHub Actions: tests)
                                        |
                              (Jenkins: tests + build + deploy)
                                        |
                          Docker image --kind load--> kind cluster (Kubernetes)
                                                         |
                                  web + worker + beat + postgres + redis
```

| Tool | Kaam |
| --- | --- |
| **Git / GitHub** | Code ka version control aur backup |
| **Python venv** | Libraries ko project tak seemit rakhta hai |
| **Django** | Web application |
| **SQLite** | Local database (sirf development ke liye) |
| **PostgreSQL** | Asli database (Compose, Kubernetes, Render par) |
| **Redis** | Celery ka message broker |
| **Celery worker / beat** | Background kaam aur schedule (jaise roz subah 9 baje deadline reminders) |
| **Gunicorn** | Production web server |
| **WhiteNoise** | Django ke andar se static files (CSS, JS, images) serve karta hai |
| **Docker** | App ko image mein pack karta hai taaki har jagah same chale |
| **Docker Compose** | Kai containers ek file se chalata hai |
| **GitHub Actions** | Har push par checks aur tests (`.github/workflows/ci.yml`) |
| **Jenkins** | Local CI/CD: test, image build, kind mein deploy (`Jenkinsfile`) |
| **kind** | Docker containers ke andar local Kubernetes cluster |
| **kubectl** | Kubernetes ko control karne ka command line tool |
| **Render** | Public demo hosting (`render.yaml`) |
| **Postman** | API testing (`postman/` folder) |

---

## Part 3: Git aur GitHub

```bash
git status --short
git log -1 --oneline
git add static/css/site.css accounts/templates/accounts/base.html
git commit -m "Update UI to Stitch design"
git push
```

Naam se files add karo. `git add .` mat chalao, warna `.env`, `db.sqlite3`, `venv` jaisi cheezein bhi ja sakti hain.

Push mein ye files mat daalo: `.env`, `db.sqlite3`, `venv/`, `.backup-*`, `.hallmark/`, `.claude/`, kubeconfig.

---

## Part 4: Project ke checks aur tests

```powershell
$env:DJANGO_DEBUG="true"; $env:DB_ENGINE="sqlite"; $env:DJANGO_SECRET_KEY="test-key-for-checks-only-0123456789"; $env:DJANGO_ALLOWED_HOSTS="testserver,localhost"
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\venv\Scripts\python.exe manage.py test
```

- `check`: settings aur code mein koi galti to nahi
- `makemigrations --check`: model badle hain par migration file nahi bani, to ye fail hota hai
- `test`: saare tests (abhi 19)

PostgreSQL ke saath CI wala suite:

```bash
docker compose -f docker-compose.ci.yml up --build --abort-on-container-exit --exit-code-from tests tests
docker compose -f docker-compose.ci.yml down --remove-orphans
```

---

## Part 5: Docker

Dockerfile app ki image banata hai.

```bash
docker build -t securepay:2 .          # image banao
docker images                          # images ki list
docker ps -a                           # saare containers (chalte aur band)
docker logs <container-name>           # container ke logs
docker stop <container-name>           # band karo
docker start <container-name>          # dobara chalao
```

`-t securepay:2` mein `securepay` image ka naam hai aur `2` tag hai.

---

## Part 6: Jenkins

Jenkins `Jenkinsfile` padhta hai aur ye stages chalata hai:

1. Git se code checkout
2. PostgreSQL ke saath system checks, migration check aur tests
3. Image build (`securepay:${BUILD_NUMBER}`)
4. Image ko kind cluster mein load karna
5. Database aur Redis apply karna
6. Migration Job chalana
7. Web, worker aur beat apply karke wait karna

Isme registry push nahi hota, image seedha kind ke andar load hoti hai.

```bash
sudo systemctl status jenkins --no-pager
sudo -u jenkins kubectl config current-context
sudo -u jenkins kubectl get nodes
sudo -u jenkins kind get clusters
```

Jenkins UI mein **Build Now** dabao aur Console Output mein `Finished: SUCCESS` dekho.

---

## Part 7: kind aur kubectl (Kubernetes)

### Pehle kahan chalana hai

Ye sab commands **Ubuntu WSL** mein chalte hain, PowerShell ya Git Bash mein nahi. PowerShell ka `kubectl` Docker Desktop ko dekhta hai, jahan `kind-securepay` context hai hi nahi. Isliye "context nahi mila" aur "docker API nahi mila" jaise errors aate hain.

```powershell
wsl -l -v          # Ubuntu Running hona chahiye
wsl -d Ubuntu      # Ubuntu ke andar jao
```

### Cluster check

```bash
docker ps -a
kind get clusters
kubectl config get-contexts
kubectl config use-context kind-securepay
kubectl config current-context
kubectl get nodes -o wide
```

SecurePay ka context `kind-securepay` hai aur cluster `securepay`. Kisi bhi SecurePay command se pehle `kubectl config current-context` se check karo. Dusre clusters (jaise InfraFlow) ko mat chhuo.

Node band ho to:

```bash
docker start securepay-control-plane
kubectl get nodes
```

### Naya cluster banana (sirf jab sach mein rebuild karna ho)

Ye purana SecurePay demo data mita deta hai.

```bash
kind create cluster --name securepay --image kindest/node:v1.36.1 --wait 5m
kubectl apply -f k8s/namespace.yaml
```

Secret `securepay-secrets` ek baar banta hai (`DJANGO_SECRET_KEY`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`) aur Git mein nahi hota. Values commands mein random generate hoti hain (`openssl rand -hex`), kahin likhi nahi jaati.

### Haath se deploy

```bash
cd /mnt/c/Users/Saarvi/Desktop/SecurePay/SecurePay

# 1. Dekho kaunsi image abhi chal rahi hai
kubectl -n securepay get deployment securepay-web -o jsonpath='{.spec.template.spec.containers[0].image}{"\n"}'

# 2. Build aur cluster mein load (tag wahi do jo upar aaya, jaise securepay:2)
docker build -t securepay:2 .
kind load docker-image securepay:2 --name securepay

# 3. Pods dobara banao taaki nayi image uthe
kubectl -n securepay rollout restart deployment/securepay-web deployment/securepay-worker deployment/securepay-beat
kubectl -n securepay rollout status deployment/securepay-web --timeout=240s
```

Poora deploy (naye cluster par) ke liye:

```bash
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/postgres.yaml
kubectl apply -f k8s/redis.yaml
kubectl -n securepay rollout status statefulset/securepay-db --timeout=300s
kubectl -n securepay rollout status deployment/securepay-redis --timeout=180s
kubectl apply -f k8s/migration-job.yaml
kubectl -n securepay wait --for=condition=complete job/securepay-migrate --timeout=300s
kubectl apply -f k8s/app.yaml
```

Jenkins deploy ke baad `securepay:dev` apply mat karna, wo build-number wali image badal deta hai.

### Verify

```bash
kubectl -n securepay get deployments,statefulsets,pods,services,jobs,pvc -o wide
kubectl -n securepay get events --sort-by=.lastTimestamp
kubectl -n securepay logs deployment/securepay-web --tail=100
kubectl -n securepay logs deployment/securepay-worker --tail=100
kubectl -n securepay logs statefulset/securepay-db --tail=100
kubectl -n securepay describe pod <pod-name>
kubectl -n securepay describe secret securepay-secrets   # sirf key ke naam dikhata hai, value nahi
```

Theek hone par: web, worker, beat, Redis Available; DB StatefulSet Ready; migrate Job Complete; PVCs Bound.

### Site kholna

Ek WSL terminal mein ye chalta rehne do:

```bash
kubectl -n securepay port-forward service/securepay-web 8000:8000
```

Phir `curl -i http://localhost:8000/healthz/` aur browser mein `http://localhost:8000`. Terminal band hone par port-forward bhi band ho jaata hai.

---

## Part 8: Cluster ko band aur chalu karna

```bash
# SecurePay cluster band (data bachta hai)
docker stop securepay-control-plane

# Dobara chalu
docker start securepay-control-plane
kubectl get nodes
```

Kisi kind cluster ka container rokne se uska data delete nahi hota. Do clusters ek saath chalane se laptop ki RAM aur CPU par bojh padta hai.

---

## Part 9: Troubleshooting

| Problem | Kya karo |
| --- | --- |
| `kubectl: no context kind-securepay` | PowerShell mein ho. `wsl -d Ubuntu` se Ubuntu mein jao |
| `docker API ... not found` (PowerShell mein) | Wahi, Docker Engine Ubuntu mein hai. Ubuntu mein `docker ps -a` chalao |
| Node connection refused | `docker start securepay-control-plane` |
| `ImagePullBackOff` | Image cluster mein load nahi hui. `kind load docker-image ... --name securepay` |
| PVC `Pending` | `kubectl get storageclass` aur local-path-provisioner pod check karo |
| Web ya DB ready nahi | `kubectl -n securepay describe pod <pod>` aur logs dekho. PVC ya DB password ko mat chhedo |
| Namespace `Terminating` | Events dekho. Finalizers andhadhund mat hatao |
| Naya UI nahi dikha | `rollout restart` karo aur browser mein `Ctrl+Shift+R` |
| Port 8000 busy | Doosra server band karo ya `runserver 8001` chalao |

---

## Part 10: Render par public demo

`render.yaml` Blueprint hai: ek Docker web service, free PostgreSQL aur free Redis. `scripts/render_start.sh` migrations, `collectstatic` aur gunicorn chalata hai. `master` branch tab deploy hoti hai jab GitHub Actions ke checks pass hon. Secrets Render dashboard mein dalte hain, Git mein nahi. Free plan par uploaded files redeploy par mit jaati hain.

---

## Part 11: Yaad rakhne wali baatein

- Payments sirf simulated hain. Koi asli paisa, card ya bank data nahi hai.
- Kubernetes ke saare commands Ubuntu WSL mein, aur SecurePay ka context hamesha `kind-securepay`.
- Jenkins Git se build karta hai, to changes commit aur push karna zaroori hai.
- Secret kabhi print, paste ya commit nahi karna.
- `docker compose down -v` aur `kind delete cluster --name securepay` data mita dete hain. Tabhi chalao jab sach mein chahiye.
