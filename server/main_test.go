package main
import("context";"encoding/json";"net/http/httptest";"net/http";"strings";"testing";"time";"github.com/coder/websocket")
func TestHubCapacity(t *testing.T){
 h:=newHub();var clients []*Client
 for i:=0;i<5;i++{c:=h.add();if c==nil{t.Fatal("capacity early")};clients=append(clients,c)}
 if h.add()!=nil{t.Fatal("sixth admitted")}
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
