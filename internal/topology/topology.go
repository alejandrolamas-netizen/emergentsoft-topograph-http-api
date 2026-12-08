package topology

import (
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"strconv"
	"strings"
)

type Instance struct {
	InstanceID        string   `json:"instance_id"`
	Region            string   `json:"region,omitempty"`
	NetworkPath       []string `json:"network_path,omitempty"`
	AcceleratorDomain string   `json:"accelerator_domain,omitempty"`
}

type Response struct {
	Items      []Instance `json:"items"`
	NextCursor *string    `json:"next_cursor"`
}

type Inventory interface {
	List() []Instance
}

type StaticInventory struct {
	Items []Instance
}

func (s StaticInventory) List() []Instance {
	out := make([]Instance, len(s.Items))
	copy(out, s.Items)
	return out
}

func Validate(items []Instance) error {
	seen := make(map[string]struct{}, len(items))
	for i, item := range items {
		if strings.TrimSpace(item.InstanceID) == "" {
			return fmt.Errorf("items[%d].instance_id must be a non-empty string", i)
		}
		if _, ok := seen[item.InstanceID]; ok {
			return fmt.Errorf("duplicate instance_id %q", item.InstanceID)
		}
		seen[item.InstanceID] = struct{}{}
		if len(item.NetworkPath) == 0 && strings.TrimSpace(item.AcceleratorDomain) == "" {
			return fmt.Errorf("items[%d] must include network_path, accelerator_domain, or both", i)
		}
		for j, switchID := range item.NetworkPath {
			if strings.TrimSpace(switchID) == "" {
				return fmt.Errorf("items[%d].network_path[%d] must be non-empty", i, j)
			}
		}
	}
	return nil
}

type Handler struct {
	Inventory Inventory
	PageSize  int
	APIKey    string
}

func (h Handler) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		w.Header().Set("Allow", http.MethodGet)
		writeError(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}
	if h.APIKey != "" && r.Header.Get("Authorization") != "Bearer "+h.APIKey {
		writeError(w, http.StatusUnauthorized, "missing or invalid bearer token")
		return
	}
	if h.Inventory == nil {
		writeError(w, http.StatusInternalServerError, "inventory is not configured")
		return
	}

	items := h.Inventory.List()
	if err := Validate(items); err != nil {
		writeError(w, http.StatusInternalServerError, "inventory validation failed: "+err.Error())
		return
	}

	pageSize := h.PageSize
	if pageSize <= 0 {
		pageSize = 100
	}
	if raw := r.URL.Query().Get("limit"); raw != "" {
		n, err := strconv.Atoi(raw)
		if err != nil || n < 1 || n > 1000 {
			writeError(w, http.StatusBadRequest, "limit must be an integer between 1 and 1000")
			return
		}
		pageSize = n
	}
	offset, err := decodeCursor(r.URL.Query().Get("cursor"))
	if err != nil || offset > len(items) {
		writeError(w, http.StatusBadRequest, "invalid cursor")
		return
	}

	end := offset + pageSize
	if end > len(items) {
		end = len(items)
	}
	next := (*string)(nil)
	if end < len(items) {
		value := base64.RawURLEncoding.EncodeToString([]byte(strconv.Itoa(end)))
		next = &value
	}
	writeJSON(w, http.StatusOK, Response{Items: items[offset:end], NextCursor: next})
}

func decodeCursor(cursor string) (int, error) {
	if cursor == "" {
		return 0, nil
	}
	raw, err := base64.RawURLEncoding.DecodeString(cursor)
	if err != nil {
		return 0, err
	}
	offset, err := strconv.Atoi(string(raw))
	if err != nil || offset < 0 {
		return 0, errors.New("invalid cursor offset")
	}
	return offset, nil
}

func writeJSON(w http.ResponseWriter, status int, value any) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(value)
}

func writeError(w http.ResponseWriter, status int, message string) {
	writeJSON(w, status, map[string]string{"error": message})
}
