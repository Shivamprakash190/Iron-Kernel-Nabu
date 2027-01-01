package com.iron.connect;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.cert.X509Certificate;
import java.util.Locale;
import javax.net.ssl.*;
import org.json.JSONObject;

final class LinkClient {
    final String host, base; final SSLSocketFactory ssl; volatile String cookie;
    LinkClient(String addr,String pin) throws Exception{
        addr=addr.trim().replaceFirst("^https://",""); if(!addr.contains(":"))addr+=":8766";
        if(!addr.matches("[0-9]{1,3}(\\.[0-9]{1,3}){3}:[0-9]{1,5}"))throw new IOException("Enter the PC private IPv4 address and port.");
        String[] hp=addr.split(":"); String[] nums=hp[0].split("\\.");int[] oct=new int[4];for(int i=0;i<4;i++){oct[i]=Integer.parseInt(nums[i]);if(oct[i]>255)throw new IOException("Invalid IP");}
        if(!(oct[0]==10||(oct[0]==172&&oct[1]>=16&&oct[1]<=31)||(oct[0]==192&&oct[1]==168)||(oct[0]==169&&oct[1]==254)))throw new IOException("Private network address required.");
        int port=Integer.parseInt(hp[1]);if(port<1024||port>65535)throw new IOException("Invalid port");
        host=oct[0]+"."+oct[1]+"."+oct[2]+"."+oct[3];base="https://"+host+":"+port;
        String expected=pin.replace("-","").replace(" ","").toUpperCase(Locale.ROOT);
        if(!expected.matches("([A-F0-9]{32}|[A-F0-9]{64})"))throw new IOException("Enter 32 or 64 hexadecimal characters from the PC certificate fingerprint.");
        X509TrustManager trust=new X509TrustManager(){
            public X509Certificate[] getAcceptedIssuers(){return new X509Certificate[0];}
            public void checkClientTrusted(X509Certificate[] a,String b)throws java.security.cert.CertificateException{throw new java.security.cert.CertificateException("Client cert unsupported");}
            public void checkServerTrusted(X509Certificate[] chain,String auth)throws java.security.cert.CertificateException{
                try{if(chain==null||chain.length==0)throw new Exception("No server certificate");chain[0].checkValidity();String actual=hex(MessageDigest.getInstance("SHA-256").digest(chain[0].getEncoded()));
                    if(!MessageDigest.isEqual(actual.substring(0,expected.length()).getBytes(StandardCharsets.US_ASCII),expected.getBytes(StandardCharsets.US_ASCII)))throw new Exception("Fingerprint mismatch");
                }catch(Exception e){throw new java.security.cert.CertificateException("PC certificate does not match the pairing fingerprint.",e);}
            }
        };
        SSLContext ctx=SSLContext.getInstance("TLS");ctx.init(null,new TrustManager[]{trust},null);ssl=ctx.getSocketFactory();
    }
    static String hex(byte[] bytes){StringBuilder b=new StringBuilder();for(byte v:bytes)b.append(String.format(Locale.ROOT,"%02X",v&255));return b.toString();}
    HttpsURLConnection open(String path,String method) throws IOException{
        HttpsURLConnection c=(HttpsURLConnection)new URL(base+path).openConnection();c.setSSLSocketFactory(ssl);c.setHostnameVerifier((hostname,session)->host.equals(hostname));c.setInstanceFollowRedirects(false);
        c.setConnectTimeout(10000);c.setReadTimeout(30000);c.setRequestMethod(method);c.setRequestProperty("Origin",base);c.setRequestProperty("Accept-Encoding","identity");
        if(cookie!=null)c.setRequestProperty("Cookie",cookie);return c;
    }
    JSONObject result(HttpsURLConnection c)throws Exception{
        int status=c.getResponseCode();String token=c.getHeaderField("Set-Cookie");if(token!=null&&token.startsWith("iron_session="))cookie=token.split(";",2)[0];
        InputStream stream=status>=200&&status<300?c.getInputStream():c.getErrorStream();String text="";
        if(stream!=null)try(InputStream in=stream;ByteArrayOutputStream out=new ByteArrayOutputStream()){byte[] buf=new byte[8192];int n;while((n=in.read(buf))!=-1){if(out.size()+n>2*1024*1024)throw new IOException("Response too large");out.write(buf,0,n);}text=new String(out.toByteArray(),StandardCharsets.UTF_8);}
        JSONObject data;try{data=new JSONObject(text);}catch(Exception e){throw new IOException("PC returned status "+status,e);}if(status<200||status>=300)throw new IOException(data.optString("error","PC returned "+status));return data;
    }
    JSONObject json(String path,JSONObject body)throws Exception{
        HttpsURLConnection c=open(path,body==null?"GET":"POST");try{if(body!=null){byte[] bytes=body.toString().getBytes(StandardCharsets.UTF_8);c.setDoOutput(true);c.setRequestProperty("Content-Type","application/json");c.setFixedLengthStreamingMode(bytes.length);try(OutputStream out=c.getOutputStream()){out.write(bytes);}}return result(c);}finally{c.disconnect();}
    }
}
