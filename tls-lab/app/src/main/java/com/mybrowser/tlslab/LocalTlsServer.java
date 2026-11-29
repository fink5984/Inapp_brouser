package com.mybrowser.tlslab;

import android.content.res.Resources;
import javax.net.ssl.*;
import java.net.*;
import java.io.*;
import java.security.KeyStore;
import java.nio.charset.StandardCharsets;

final class LocalTlsServer implements AutoCloseable {
    private final SSLServerSocket listener;
    private volatile boolean closed;
    LocalTlsServer(Resources res,int resource) throws Exception {
        char[] password="local-lab-only".toCharArray();
        KeyStore ks=KeyStore.getInstance("PKCS12");
        try(InputStream in=res.openRawResource(resource)){ks.load(in,password);}
        KeyManagerFactory km=KeyManagerFactory.getInstance(KeyManagerFactory.getDefaultAlgorithm());
        km.init(ks,password);
        SSLContext ctx=SSLContext.getInstance("TLS");
        ctx.init(km.getKeyManagers(),null,null);
        listener=(SSLServerSocket)ctx.getServerSocketFactory().createServerSocket(0,8,InetAddress.getByName("127.0.0.1"));
        Thread worker=new Thread(this::serve,"local-tls-lab-"+port());
        worker.setDaemon(true);
        worker.start();
    }
    int port(){return listener.getLocalPort();}
    private void serve(){
        while(!closed){
            try(SSLSocket socket=(SSLSocket)listener.accept()){
                socket.setSoTimeout(4000);
                socket.startHandshake();
                InputStream in=socket.getInputStream();
                int state=0;
                for(int count=0;count<16384;count++){
                    int ch=in.read();
                    if(ch<0)break;
                    if(state==0 && ch==13)state=1;
                    else if(state==1 && ch==10)state=2;
                    else if(state==2 && ch==13)state=3;
                    else if(state==3 && ch==10){state=4;break;}
                    else state=ch==13?1:0;
                }
                if(state!=4)continue;
                byte[] body="<!doctype html><html><head><title>TLS LAB OK</title></head><body>Authenticated local test page</body></html>".getBytes(StandardCharsets.UTF_8);
                OutputStream out=socket.getOutputStream();
                out.write(("HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nContent-Length: "+body.length+"\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n").getBytes(StandardCharsets.US_ASCII));
                out.write(body);out.flush();
            }catch(IOException e){if(closed)return;}
        }
    }
    @Override public void close(){closed=true;try{listener.close();}catch(IOException ignored){}}
}
