terraform {
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0.0"
    }
  }
}

# Variable is now simpler to match the new provision.py output
variable "students" {
  type = map(object({
    email = string
    key   = string
  }))
}

# This resource is unchanged
resource "docker_image" "oracle" {
  name = "oracle-server"
  build {
    context = "." # Looks for Dockerfile in this directory
  }
}

# This resource is unchanged
resource "docker_network" "oracle_net" {
  name = "oracle-net"
}

# This resource is unchanged
resource "docker_container" "traefik" {
  name  = "traefik"
  image = "traefik:v2.10"
  restart = "always"
  command = [
    "--providers.docker=true",
    "--providers.docker.exposedbydefault=false",
    "--entrypoints.web.address=:80"
  ]
  ports {
    internal = 80
    external = 80 # Host port 80 -> Traefik container port 80
  }
  networks_advanced {
    name = docker_network.oracle_net.name
  }
  volumes {
    host_path      = "/var/run/docker.sock"
    container_path = "/var/run/docker.sock"
    read_only      = true
  }
}

# Redis container for global rate limiting
resource "docker_container" "redis" {
  name    = "redis"
  image   = "redis:7-alpine"
  restart = "always"
  
  networks_advanced {
    name = docker_network.oracle_net.name
  }
  
  # Persist data to disk (optional but recommended)
  volumes {
    host_path      = "${path.cwd}/redis-data"
    container_path = "/data"
  }
  
  # Enable append-only file for persistence
  command = ["redis-server", "--appendonly", "yes"]
}

# Landing page container (no ORACLE_KEY set)
resource "docker_container" "landing_page" {
  name    = "oracle-landing"
  image   = docker_image.oracle.name
  restart = "always"
  networks_advanced {
    name = docker_network.oracle_net.name
  }

  # No ORACLE_KEY environment variable - will show landing page
  env = ["REDIS_HOST=redis"]

  labels {
    label = "traefik.enable"
    value = "true"
  }
  labels {
    # Match root path only (not prefixes)
    label = "traefik.http.routers.landing.rule"
    value = "Path(`/`)"
  }
  labels {
    label = "traefik.http.routers.landing.entrypoints"
    value = "web"
  }
  labels {
    # Higher priority to match before student paths
    label = "traefik.http.routers.landing.priority"
    value = "1"
  }
  labels {
    label = "traefik.http.services.landing.loadbalancer.server.port"
    value = "8000"
  }
}

# --- THIS IS THE UPDATED RESOURCE ---
resource "docker_container" "student_oracles" {
  # This loops over every student in your students.auto.tfvars.json
  # 'each.key' is the roll number (e.g., "cs22btech11004")
  # 'each.value' is the object { email = "...", key = "..." }
  for_each = var.students

  name    = "oracle-${each.key}" # e.g., oracle-cs22btech11004
  image   = docker_image.oracle.name
  restart = "always"
  networks_advanced {
    name = docker_network.oracle_net.name
  }

  # Inject the unique key and Redis host
  env = [
    "ORACLE_KEY=${each.value.key}",
    "REDIS_HOST=redis"
  ]

  # --- ALL LABELS ARE UPDATED FOR PATH-BASED ROUTING ---
  labels {
    label = "traefik.enable"
    value = "true"
  }
  labels {
    # 1. The routing rule.
    #    This matches any request that STARTS WITH /<roll_number>
    #    e.g., /cs22btech11004 or /cs22btech11004/api/encrypt
    label = "traefik.http.routers.${each.key}.rule"
    value = "PathPrefix(`/${each.key}`)"
  }
  labels {
    label = "traefik.http.routers.${each.key}.entrypoints"
    value = "web"
  }
  labels {
    # 2. Define a "middleware" that will remove the prefix.
    #    e.g., it turns "/cs22btech11004/api/encrypt" into "/api/encrypt"
    label = "traefik.http.middlewares.${each.key}-strip.stripprefix.prefixes"
    value = "/${each.key}"
  }
  labels {
    # 3. Apply this new middleware to our student's router.
    label = "traefik.http.routers.${each.key}.middlewares"
    value = "${each.key}-strip"
  }
  labels {
    # 4. Point to the container's service (this is the same as before)
    #    All requests go to port 8000 on the container.
    label = "traefik.http.services.${each.key}.loadbalancer.server.port"
    value = "8000"
  }
}