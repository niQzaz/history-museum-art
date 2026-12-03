package main
import("context";"encoding/json";"net/http/httptest";"net/http";"strings";"testing";"time";"github.com/coder/websocket")
func TestHubCapacity(t *testing.T){
 h:=newHub();var clients []*Client
 for i:=0;i<capacity;i++{c:=h.add();if c==nil{t.Fatal("capacity early")};clients=append(clients,c)}
 if h.add()!=nil{t.Fatal("41st admitted")}
 h.remove(clients[0]);if h.add()==nil{t.Fatal("slot not released")}
}
func TestPose(t *testing.T){
 if !valid(Pose{X:1,Y:1.65,Z:0,Yaw:1})||valid(Pose{X:999,Y:1.65}){t.Fatal("bounds")}
}
func TestOrigin(t *testing.T){
 r:=httptest.NewRequest("GET","https://museum.example/ws",nil)
 r.Header.Set("Origin","https://evil.example");if allowed(r){t.Fatal("foreign origin")}
 r.Header.Set("Origin","https://niqzaz.github.io");if !allowed(r){t.Fatal("pages rejected")}
}
func TestSocket(t *testing.T){
 h:=newHub();srv:=httptest.NewServer(handler(h,t.TempDir()));defer srv.Close()
 done:=make(chan struct{});defer close(done)
 go func(){ticker:=time.NewTicker(10*time.Millisecond);defer ticker.Stop();for{select{case <-done:return;case <-ticker.C:h.broadcast()}}}()
 ctx,cancel:=context.WithTimeout(context.Background(),5*time.Second);defer cancel()
 dial:=func()*websocket.Conn{
  c,_,e:=websocket.Dial(ctx,"ws"+strings.TrimPrefix(srv.URL,"http")+"/ws",&websocket.DialOptions{HTTPHeader:http.Header{"Origin":[]string{srv.URL}}});if e!=nil{t.Fatal(e)};return c
 }
 a,b:=dial(),dial();defer a.CloseNow();defer b.CloseNow()
 if e:=a.Write(ctx,websocket.MessageText,[]byte(`{"type":"pose","x":5,"y":1.65,"z":0,"yaw":0,"moving":true}`));e!=nil{t.Fatal(e)}
 for{_,raw,e:=b.Read(ctx);if e!=nil{t.Fatal(e)};var p Packet;if json.Unmarshal(raw,&p)!=nil{t.Fatal("bad packet")};if len(p.Players)>0&&p.Players[0].X==5&&p.Players[0].ID!=p.You{break}}
}

func TestClassroomSockets(t *testing.T){
 h:=newHub();srv:=httptest.NewServer(handler(h,t.TempDir()));defer srv.Close()
 done:=make(chan struct{});defer close(done)
 go func(){ticker:=time.NewTicker(20*time.Millisecond);defer ticker.Stop();for{select{case <-done:return;case <-ticker.C:h.broadcast()}}}()
 ctx,cancel:=context.WithTimeout(context.Background(),20*time.Second);defer cancel()
 dial:=func()*websocket.Conn{
  c,_,e:=websocket.Dial(ctx,"ws"+strings.TrimPrefix(srv.URL,"http")+"/ws",&websocket.DialOptions{HTTPHeader:http.Header{"Origin":[]string{"https://niqzaz.github.io"}}});if e!=nil{t.Fatal(e)};return c
 }
 clients:=make([]*websocket.Conn,0,capacity)
 for i:=0;i<capacity;i++{
  c:=dial();c.SetReadLimit(32768);clients=append(clients,c);defer c.CloseNow()
  b,_:=json.Marshal(struct{Type string `json:"type"`;Pose}{"pose",Pose{X:float64(i),Y:1.65,Z:0,Yaw:0}})
  if e:=c.Write(ctx,websocket.MessageText,b);e!=nil{t.Fatal(e)}
 }
 readUntil:=func(c *websocket.Conn,match func(Packet)bool)Packet{
  for{_,b,e:=c.Read(ctx);if e!=nil{t.Fatal(e)};var p Packet;if e=json.Unmarshal(b,&p);e!=nil{t.Fatal(e)};if match(p){return p}}
 }
 for _,c:=range clients{
  p:=readUntil(c,func(p Packet)bool{return p.Type=="state"&&len(p.Players)==capacity})
  if p.Limit!=capacity{t.Fatal("wrong limit")}
  seen:=map[string]bool{};colors:=[paletteSize]int{}
  for _,a:=range p.Players{if seen[a.ID]||a.Color<0||a.Color>=paletteSize{t.Fatal("bad player")};seen[a.ID]=true;colors[a.Color]++}
  if !seen[p.You]{t.Fatal("missing self")};for _,n:=range colors{if n!=capacity/paletteSize{t.Fatal("unbalanced palette")}}
 }
 extra:=dial();defer extra.CloseNow()
 if p:=readUntil(extra,func(p Packet)bool{return p.Type=="full"});p.Limit!=capacity{t.Fatal("wrong full limit")}
 // Exercise simultaneous motion for 10 rounds, drain each snapshot, verify final positions.
 for round:=1;round<=10;round++{
  for i,c:=range clients{
   b,_:=json.Marshal(struct{Type string `json:"type"`;Pose}{"pose",Pose{X:float64(i),Y:1.65,Z:float64(round)/10,Yaw:0,Moving:true}})
   if e:=c.Write(ctx,websocket.MessageText,b);e!=nil{t.Fatal(e)}
  }
  for _,c:=range clients{readUntil(c,func(p Packet)bool{
   if len(p.Players)!=capacity{return false};for _,a:=range p.Players{if a.Z!=float64(round)/10||!a.Moving{return false}};return true
  })}
  time.Sleep(100*time.Millisecond)
 }
 clients[0].CloseNow()
 readUntil(clients[1],func(p Packet)bool{return len(p.Players)==capacity-1})
 replacement:=dial();defer replacement.CloseNow()
 if e:=replacement.Write(ctx,websocket.MessageText,[]byte(`{"type":"pose","x":1,"y":1.65,"z":0,"yaw":0,"moving":false}`));e!=nil{t.Fatal(e)}
 readUntil(clients[1],func(p Packet)bool{return len(p.Players)==capacity})
}
