package main

import (
	"encoding/json"
	"log"
	"net/http"
	"os"
	"strconv"
	"strings"
	"time"

	"github.com/alejandrolamas-netizen/emergentsoft-topograph-http-api/internal/topology"
)

func main() {
	fixturePath := env("TOPOLOGY_FIXTURE", "examples/mokka-topology.json")
	raw, err := os.ReadFile(fixturePath)
	if err != nil {
		log.Fatalf("read topology fixture %q: %v", fixturePath, err)
	}
	var items []topology.Instance
	if err := json.Unmarshal(raw, &items); err != nil {
		log.Fatalf("parse topology fixture: %v", err)
	}
	if err := topology.Validate(items); err != nil {
		log.Fatalf("invalid topology fixture: %v", err)
	}

	pageSize, _ := strconv.Atoi(env("PAGE_SIZE", "100"))
	handler := topology.Handler{
		Inventory: topology.StaticInventory{Items: items},
		PageSize:  pageSize,
		APIKey:    os.Getenv("TOPOLOGY_API_KEY"),
	}

	mux := http.NewServeMux()
	mux.Handle("/topology", handler)
	mux.HandleFunc("/healthz", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != http.MethodGet {
			w.Header().Set("Allow", http.MethodGet)
			http.Error(w, "method not allowed", http.StatusMethodNotAllowed)
			return
		}
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte("{\"status\":\"ok\"}\n"))
	})

	addr := env("LISTEN_ADDR", ":8080")
	server := &http.Server{
		Addr:              addr,
		Handler:           securityHeaders(mux),
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       10 * time.Second,
		WriteTimeout:      30 * time.Second,
		IdleTimeout:       60 * time.Second,
	}
	log.Printf("EmergentSoft Topograph HTTP API listening on %s (fixture=%s)", addr, fixturePath)
	log.Fatal(server.ListenAndServe())
}

func securityHeaders(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("X-Content-Type-Options", "nosniff")
		w.Header().Set("Cache-Control", "no-store")
		next.ServeHTTP(w, r)
	})
}

func env(key, fallback string) string {
	value := strings.TrimSpace(os.Getenv(key))
	if value == "" {
		return fallback
	}
	return value
}
