package topology

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"
)

func sampleItems() []Instance {
	return []Instance{
		{InstanceID: "gpu-01", Region: "lab-a", NetworkPath: []string{"leaf-01", "spine-01", "core-01"}, AcceleratorDomain: "nvlink-lab"},
		{InstanceID: "gpu-02", Region: "lab-a", NetworkPath: []string{"leaf-02", "spine-01", "core-01"}},
	}
}

func TestValidate(t *testing.T) {
	if err := Validate(sampleItems()); err != nil {
		t.Fatalf("expected valid inventory, got %v", err)
	}
	cases := [][]Instance{
		{{InstanceID: "", NetworkPath: []string{"leaf"}}},
		{{InstanceID: "gpu-01"}},
		{{InstanceID: "gpu-01", NetworkPath: []string{"leaf"}}, {InstanceID: "gpu-01", AcceleratorDomain: "nvlink"}},
		{{InstanceID: "gpu-01", NetworkPath: []string{" "}}},
	}
	for i, items := range cases {
		if err := Validate(items); err == nil {
			t.Errorf("case %d: expected validation error", i)
		}
	}
}

func TestPagination(t *testing.T) {
	h := Handler{Inventory: StaticInventory{Items: sampleItems()}, PageSize: 1}
	first := httptest.NewRecorder()
	h.ServeHTTP(first, httptest.NewRequest(http.MethodGet, "/topology", nil))
	if first.Code != http.StatusOK {
		t.Fatalf("first page status = %d", first.Code)
	}
	var page1 Response
	if err := json.Unmarshal(first.Body.Bytes(), &page1); err != nil {
		t.Fatal(err)
	}
	if len(page1.Items) != 1 || page1.NextCursor == nil {
		t.Fatalf("unexpected first page: %+v", page1)
	}

	second := httptest.NewRecorder()
	req := httptest.NewRequest(http.MethodGet, "/topology?cursor="+*page1.NextCursor, nil)
	h.ServeHTTP(second, req)
	var page2 Response
	if err := json.Unmarshal(second.Body.Bytes(), &page2); err != nil {
		t.Fatal(err)
	}
	if len(page2.Items) != 1 || page2.NextCursor != nil || page2.Items[0].InstanceID != "gpu-02" {
		t.Fatalf("unexpected second page: %+v", page2)
	}
}

func TestBearerAuthentication(t *testing.T) {
	h := Handler{Inventory: StaticInventory{Items: sampleItems()}, APIKey: "test-secret"}
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/topology", nil))
	if rec.Code != http.StatusUnauthorized {
		t.Fatalf("status = %d, want 401", rec.Code)
	}

	req := httptest.NewRequest(http.MethodGet, "/topology", nil)
	req.Header.Set("Authorization", "Bearer test-secret")
	rec = httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	if rec.Code != http.StatusOK {
		t.Fatalf("status = %d, want 200", rec.Code)
	}
}

func TestMethodNotAllowed(t *testing.T) {
	h := Handler{Inventory: StaticInventory{Items: sampleItems()}}
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, httptest.NewRequest(http.MethodPost, "/topology", nil))
	if rec.Code != http.StatusMethodNotAllowed {
		t.Fatalf("status = %d, want 405", rec.Code)
	}
}
