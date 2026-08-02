package main

import (
    "fmt"
    "net/http"
    "time"
    "encoding/json"
    "github.com/gorilla/websocket"
)

var upgrader = websocket.Upgrader{
    CheckOrigin: func(r *http.Request) bool { return true },
}

type DroneData struct {
    Drone   int     `json:"drone"`
    Lat     float64 `json:"lat"`
    Lon     float64 `json:"lon"`
    Battery int     `json:"battery"`
}

func handler(w http.ResponseWriter, r *http.Request) {
    conn, err := upgrader.Upgrade(w, r, nil)
    if err != nil {
        fmt.Println("Upgrade error:", err)
        return
    }
    defer conn.Close()

    for {
        data := DroneData{
            Drone:   1,
            Lat:     31.5017 + (float64(time.Now().Second()%10) / 1000.0),
            Lon:     34.4668 + (float64(time.Now().Minute()%10) / 1000.0),
            Battery: 80 + time.Now().Second()%20,
        }
        msg, err := json.Marshal(data)
        if err != nil {
            fmt.Println("Marshal error:", err)
            continue
        }
        err = conn.WriteMessage(websocket.TextMessage, msg)
        if err != nil {
            fmt.Println("Write error:", err)
            break
        }
        time.Sleep(1 * time.Second)
    }
}

func main() {
    http.HandleFunc("/ws", handler)
    fmt.Println("🚀 Go WebSocket server running on :8080")
    fmt.Println("📡 Connect to ws://localhost:8080/ws")
    err := http.ListenAndServe(":8080", nil)
    if err != nil {
        fmt.Println("Server error:", err)
    }
}