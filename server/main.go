package main

import (
 "context"
 "encoding/json"
 "fmt"
 "log"
 "math"
 "net/http"
 "net/url"
 "os"
 "path/filepath"
 "strconv"
 "strings"
 "sync"
 "time"

 "github.com/coder/websocket"
)

const capacity=5
type Pose struct {
 X float64 `json:"x"`
 Y float64 `json:"y"`
 Z float64 `json:"z"`
 Yaw float64 `json:"yaw"`
 Moving bool `json:"moving"`
}
type Player struct {
 ID string `json:"id"`
 Color int `json:"color"`
 Pose
}
type Packet struct {
 Type string `json:"type"`
 You string `json:"you,omitempty"`
 Players []Player `json:"players"`
 Limit int `json:"limit"`
}
type Client struct {
 player Player
 ready bool
 updates chan Packet
}
type Hub struct {
 mu sync.Mutex
 clients map[*Client]bool
 next uint64
 dirty bool
}
func newHub()*Hub{return &Hub{clients:make(map[*Client]bool)}}
func(h *Hub)add()*Client{
 h.mu.Lock();defer h.mu.Unlock()
 if len(h.clients)>=capacity{return nil}
 h.next++
 used:=[capacity]bool{}
 for c:=range h.clients{used[c.player.Color]=true}
 color:=0
 for used[color]{color++}
 c:=&Client{player:Player{ID:strconv.FormatUint(h.next,36),Color:color},updates:make(chan Packet,1)}
 h.clients[c]=true;h.dirty=true
 return c
}
func(h *Hub)remove(c *Client){h.mu.Lock();defer h.mu.Unlock();delete(h.clients,c);h.dirty=true}
func(h *Hub)update(c *Client,p Pose){
 h.mu.Lock();defer h.mu.Unlock()
 if !c.ready||c.player.Pose!=p{c.player.Pose=p;c.ready=true;h.dirty=true}
}
func(h *Hub)broadcast(){
 h.mu.Lock();defer h.mu.Unlock()
 if !h.dirty{return};h.dirty=false
 players:=make([]Player,0,len(h.clients))
 for c:=range h.clients{if c.ready{players=append(players,c.player)}}
 for c:=range h.clients{
  msg:=Packet{Type:"state",You:c.player.ID,Players:players,Limit:capacity}
  select{case c.updates<-msg:default:
   select{case <-c.updates:default:}
   select{case c.updates<-msg:default:}
  }
 }
}
func valid(p Pose)bool{
 for _,n:=range []float64{p.X,p.Y,p.Z,p.Yaw}{if math.IsNaN(n)||math.IsInf(n,0){return false}}
 return p.X>=-26.35&&p.X<=130.01&&math.Abs(p.Z)<=8.75&&p.Y>=0.7&&p.Y<=2.1&&math.Abs(p.Yaw)<=math.Pi+.001
}
func allowed(r *http.Request)bool{
 origin:=r.Header.Get("Origin")
 u,e:=url.Parse(origin);if e!=nil||u.Host==""||(u.Scheme!="http"&&u.Scheme!="https")||u.User!=nil{return false}
 if strings.EqualFold(u.Host,r.Host)||strings.EqualFold(u.Host,os.Getenv("RAILWAY_PUBLIC_DOMAIN")){return true}
 if origin=="https://niqzaz.github.io"{return true}
 for _,v:=range strings.Split(os.Getenv("ALLOWED_ORIGINS"),","){if origin==strings.TrimSpace(v){return true}}
 return false
}
func write(c *websocket.Conn,p Packet)error{
 ctx,cancel:=context.WithTimeout(context.Background(),3*time.Second);defer cancel()
 b,e:=json.Marshal(p);if e!=nil{return e};return c.Write(ctx,websocket.MessageText,b)
}
func(h *Hub)serveWS(w http.ResponseWriter,r *http.Request){
 if !allowed(r){http.Error(w,"Origin not allowed",http.StatusForbidden);return}
 c,e:=websocket.Accept(w,r,&websocket.AcceptOptions{InsecureSkipVerify:true});if e!=nil{return}
 defer c.CloseNow()
 c.SetReadLimit(512)
 cl:=h.add()
 if cl==nil{_ = write(c,Packet{Type:"full",Limit:capacity});_ = c.Close(websocket.StatusPolicyViolation,"museum full");return}
 defer h.remove(cl)
 ctx,cancel:=context.WithCancel(r.Context());defer cancel()
 go func(){
  for{select{case <-ctx.Done():return;case p:=<-cl.updates:if write(c,p)!=nil{cancel();return}}}
 }()
 tokens:=20.0;last:=time.Now()
 for{
  readCtx,stop:=context.WithTimeout(ctx,60*time.Second)
  typ,data,e:=c.Read(readCtx);stop()
  if e!=nil{return}
  now:=time.Now();tokens=math.Min(20,tokens+now.Sub(last).Seconds()*20);last=now
  if tokens<1{_ = c.Close(websocket.StatusPolicyViolation,"rate limit");return};tokens--
  if typ!=websocket.MessageText{continue}
  var m struct{Type string `json:"type"`;Pose}
  if json.Unmarshal(data,&m)!=nil||m.Type!="pose"||!valid(m.Pose){continue}
  h.update(cl,m.Pose)
 }
}
func handler(h *Hub,site string)http.Handler{
 mux:=http.NewServeMux()
 mux.HandleFunc("/health",func(w http.ResponseWriter,r *http.Request){
  w.Header().Set("Content-Type","application/json");fmt.Fprintln(w,`{"ok":true}`)
 })
 mux.HandleFunc("/ws",h.serveWS)
 mux.HandleFunc("/data/multiplayer.json",func(w http.ResponseWriter,r *http.Request){
  w.Header().Set("Content-Type","application/json");w.Header().Set("Cache-Control","no-store");fmt.Fprintln(w,`{"url":"same-origin"}`)
 })
 fs:=http.FileServer(http.Dir(site))
 mux.HandleFunc("/",func(w http.ResponseWriter,r *http.Request){
  if r.URL.Path!="/" && strings.HasSuffix(r.URL.Path,"/"){http.NotFound(w,r);return}
  if r.URL.Path=="/"||strings.HasSuffix(r.URL.Path,".js")||strings.HasSuffix(r.URL.Path,".json")||strings.HasSuffix(r.URL.Path,".css"){w.Header().Set("Cache-Control","no-cache")}else{w.Header().Set("Cache-Control","public, max-age=3600")}
  w.Header().Set("X-Content-Type-Options","nosniff")
  fs.ServeHTTP(w,r)
 })
 return mux
}
func main(){
 port:=os.Getenv("PORT");if port==""{port="8080"}
 site:=os.Getenv("SITE_DIR");if site==""{site="dist"}
 if _,e:=os.Stat(filepath.Join(site,"index.html"));e!=nil{log.Fatal("site missing: ",e)}
 h:=newHub()
 go func(){t:=time.NewTicker(100*time.Millisecond);defer t.Stop();for range t.C{h.broadcast()}}()
 log.Printf("Museum preview and multiplayer on :%s",port)
 log.Fatal((&http.Server{Addr:":"+port,Handler:handler(h,site),ReadHeaderTimeout:5*time.Second,IdleTimeout:60*time.Second,MaxHeaderBytes:16384}).ListenAndServe())
}
