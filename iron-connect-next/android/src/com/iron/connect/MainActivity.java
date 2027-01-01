package com.iron.connect;
import android.app.*;
import android.os.*;
import android.content.*;
import android.database.Cursor;
import android.net.Uri;
import android.provider.OpenableColumns;
import android.view.*;
import android.widget.*;
import android.graphics.Color;
import java.io.*;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Locale;
import java.util.concurrent.*;
import javax.net.ssl.HttpsURLConnection;
import org.json.*;

public class MainActivity extends Activity {
    private static final int PICK=10,SAVE=11;
    private static final long MAX=32L*1024*1024*1024;
    private final ExecutorService control=Executors.newSingleThreadExecutor(), transfer=Executors.newSingleThreadExecutor();
    private final Handler handler=new Handler(Looper.getMainLooper());
    private volatile LinkClient client; private volatile boolean busy,cancelled,visible;
    private EditText address,pin,code,device,note;
    private TextView status,sharedText,devices,transferStatus;
    private ProgressBar progress; private LinearLayout content,pair,connected,files;
    private Button cancel; private JSONObject selected;
    private String received=""; private boolean workspace;
    private int dp(int v){return (int)(v*getResources().getDisplayMetrics().density+.5);}
    private TextView label(String s,int size){TextView t=new TextView(this);t.setText(s);t.setTextSize(size);t.setTextColor(Color.rgb(21,50,40));t.setPadding(0,dp(4),0,dp(4));return t;}
    private EditText input(String hint){EditText e=new EditText(this);e.setHint(hint);e.setSingleLine(true);e.setTextSize(15);return e;}
    private Button btn(String text,Runnable r){Button b=new Button(this);b.setText(text);b.setAllCaps(false);b.setOnClickListener(v->r.run());return b;}
    private LinearLayout vertical(){LinearLayout l=new LinearLayout(this);l.setOrientation(1);return l;}
    @Override public void onCreate(Bundle state){super.onCreate(state);
        if((Build.VERSION.SDK_INT>=30?getDisplay().getDisplayId():getWindowManager().getDefaultDisplay().getDisplayId())!=Display.DEFAULT_DISPLAY){workspace=true;WorkspaceActivity.show(this);return;}
        ScrollView scroll=new ScrollView(this);scroll.setFillViewport(true);content=vertical();content.setPadding(dp(22),dp(20),dp(22),dp(30));scroll.addView(content);setContentView(scroll);
        content.addView(label("Iron Connect",30));content.addView(label("Android ↔ Windows  ·  encrypted local link",14));
        status=label("Not connected",15);content.addView(status);
        pair=vertical();content.addView(pair);pair.addView(label("Connect to your PC",20));
        address=input("PC IPv4:port (e.g. 192.168.1.5:8766)");pin=input("32-character certificate fingerprint");code=input("16-character pairing code");device=input("Device name");device.setText(Build.MODEL);
        pair.addView(address);pair.addView(pin);pair.addView(code);pair.addView(device);
        pair.addView(label("Compare the fingerprint and pairing code against those shown on the PC dashboard. Never pair using a fingerprint received from an unknown device.",12));
        pair.addView(btn("Pair with PC",this::connect));
        connected=vertical();connected.setVisibility(View.GONE);content.addView(connected);
        connected.addView(btn("Disconnect",this::disconnect));connected.addView(label("Devices & battery",20));devices=label("",14);connected.addView(devices);
        connected.addView(label("Send files",20));connected.addView(label("Up to 32 GiB per file · enough free disk space required",13));
        connected.addView(btn("Choose file",()->{if(busy){message("A transfer is already running.");return;}Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.setType("*/*");i.addCategory(Intent.CATEGORY_OPENABLE);startActivityForResult(i,PICK);}));
        transferStatus=label("",13);connected.addView(transferStatus);progress=new ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal);progress.setMax(1000);progress.setVisibility(View.GONE);connected.addView(progress);
        cancel=btn("Cancel transfer",()->{cancelled=true;transferStatus.setText("Cancelling…");});cancel.setVisibility(View.GONE);connected.addView(cancel);
        connected.addView(label("Shared files",20));files=vertical();connected.addView(files);
        connected.addView(label("Shared clipboard",20));note=new EditText(this);note.setHint("Paste or type text");note.setMinLines(2);connected.addView(note);connected.addView(btn("Paste device clipboard",()->{ClipboardManager m=(ClipboardManager)getSystemService(CLIPBOARD_SERVICE);if(m.hasPrimaryClip())note.setText(m.getPrimaryClip().getItemAt(0).coerceToText(this));}));
        connected.addView(btn("Send text",()->sendText(note.getText().toString())));
        sharedText=label("",14);sharedText.setTextIsSelectable(true);connected.addView(sharedText);connected.addView(btn("Copy received text",()->{ClipboardManager m=(ClipboardManager)getSystemService(CLIPBOARD_SERVICE);m.setPrimaryClip(ClipData.newPlainText("Iron Connect",received));message("Copied");}));
        connected.addView(btn("Refresh",this::refresh));content.addView(label("On the PC, use Independent Android Workspace to start Android apps. The workspace automatically opens when this APK runs on a secondary display.",13));
    }
    private void message(String s){runOnUiThread(()->Toast.makeText(this,s,Toast.LENGTH_LONG).show());}
    private void info(String s){runOnUiThread(()->status.setText(s));}
    private void connect(){
        String addr=address.getText().toString(), fingerprint=pin.getText().toString(), pairing=code.getText().toString(),name=device.getText().toString();info("Connecting…");
        control.execute(()->{try{LinkClient c=new LinkClient(addr,fingerprint);c.json("/api/pair",new JSONObject().put("code",pairing).put("device",name));client=c;runOnUiThread(()->{pair.setVisibility(View.GONE);connected.setVisibility(View.VISIBLE);code.setText("");status.setText("Encrypted connection to "+c.host);});refresh();}catch(Exception e){info("Connection failed: "+e.getMessage());}});
    }
    private void disconnect(){if(busy){message("Cancel or finish the current transfer first.");return;}LinkClient c=client;client=null;control.execute(()->{if(c!=null)try{c.json("/api/logout",new JSONObject());}catch(Exception ignored){}});
        connected.setVisibility(View.GONE);pair.setVisibility(View.VISIBLE);status.setText("Disconnected");}
    private boolean fetching;
    private void refresh(){if(client==null||fetching)return;fetching=true;LinkClient c=client;
        control.execute(()->{try{int level=((BatteryManager)getSystemService(BATTERY_SERVICE)).getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY);if(level>=0&&level<=100)c.json("/api/battery",new JSONObject().put("percent",level));JSONObject data=c.json("/api/state",null);runOnUiThread(()->{if(client==c)render(data);});}catch(Exception e){info("PC unavailable: "+e.getMessage());}finally{runOnUiThread(()->fetching=false);}});
    }
    private final Runnable tick=new Runnable(){public void run(){if(visible&&!workspace){refresh();handler.postDelayed(this,5000);}}};
    @Override protected void onResume(){super.onResume();visible=true;handler.removeCallbacks(tick);handler.post(tick);}
    @Override protected void onPause(){visible=false;handler.removeCallbacks(tick);super.onPause();}
    private void render(JSONObject json){
        status.setText("Encrypted connection · "+client.host);
        JSONArray ds=json.optJSONArray("devices");StringBuilder d=new StringBuilder();if(ds!=null)for(int i=0;i<ds.length();i++){JSONObject o=ds.optJSONObject(i);if(o==null)continue;d.append(o.optString("name")).append(o.optBoolean("active")?" · Online":" · Idle");if(!o.isNull("battery"))d.append(" · ").append(o.optInt("battery")).append("%");d.append("\n");}devices.setText(d.toString());
        JSONObject n=json.optJSONObject("note");received=n==null?"":n.optString("text");sharedText.setText(received.isEmpty()?"No shared text":received);
        JSONArray fs=json.optJSONArray("files");files.removeAllViews();if(fs==null||fs.length()==0){files.addView(label("No files yet",14));return;}
        for(int i=fs.length()-1;i>=0;i--){JSONObject f=fs.optJSONObject(i);if(f==null)continue;files.addView(label(f.optString("name")+" · "+size(f.optLong("size")),14));LinearLayout row=new LinearLayout(this);row.addView(btn("Save file",()->save(f)));row.addView(btn("Remove",()->new AlertDialog.Builder(this).setMessage("Remove this file from the shared session?").setNegativeButton("Cancel",null).setPositiveButton("Remove",(dialog,which)->control.execute(()->{try{client.json("/api/delete",new JSONObject().put("id",f.optString("id")));runOnUiThread(this::refresh);}catch(Exception e){message(e.getMessage());}})).show()));files.addView(row);}
    }
    private static String size(long n){if(n>=1024L*1024*1024)return String.format(Locale.ROOT,"%.2f GiB",n/(1024.0*1024*1024));if(n>=1024*1024)return String.format(Locale.ROOT,"%.1f MiB",n/(1024.0*1024));return n+" B";}
    private void sendText(String t){LinkClient c=client;if(c==null)return;control.execute(()->{try{c.json("/api/note",new JSONObject().put("text",t));runOnUiThread(()->{note.setText("");refresh();});}catch(Exception e){message(e.getMessage());}});}
    private void save(JSONObject f){if(busy){message("Finish the current transfer first.");return;}selected=f;Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT);i.setType("application/octet-stream");i.addCategory(Intent.CATEGORY_OPENABLE);i.putExtra(Intent.EXTRA_TITLE,f.optString("name","download.bin"));startActivityForResult(i,SAVE);}
    @Override protected void onActivityResult(int req,int result,Intent data){super.onActivityResult(req,result,data);if(result!=RESULT_OK||data==null||data.getData()==null||busy||client==null)return;Uri uri=data.getData();if(req==PICK)startTransfer(()->upload(uri));else if(req==SAVE&&selected!=null){JSONObject f=selected;selected=null;startTransfer(()->download(uri,f));}}
    private interface Task{void run()throws Exception;}
    private void startTransfer(Task task){busy=true;cancelled=false;progress.setProgress(0);progress.setVisibility(View.VISIBLE);cancel.setVisibility(View.VISIBLE);getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        transfer.execute(()->{try{task.run();message("Transfer complete; SHA-256 verified.");}catch(Exception e){message("Transfer not complete: "+e.getMessage());}finally{busy=false;runOnUiThread(()->{cancel.setVisibility(View.GONE);progress.setVisibility(View.GONE);getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);refresh();});}});
    }
    private void progress(long done,long total,long start){if(cancelled)throw new java.util.concurrent.CancellationException("Cancelled");long elapsed=Math.max(1,SystemClock.elapsedRealtime()-start);int v=(int)(1000.0*done/Math.max(1,total));String text=size(done)+" / "+size(total)+" · "+size(done*1000/elapsed)+"/s";runOnUiThread(()->{progress.setProgress(Math.min(1000,v));transferStatus.setText(text);});}
    private void upload(Uri uri)throws Exception{
        LinkClient c=client;String name="file";long length=-1;
        try(Cursor cur=getContentResolver().query(uri,new String[]{OpenableColumns.DISPLAY_NAME,OpenableColumns.SIZE},null,null,null)){if(cur!=null&&cur.moveToFirst()){if(!cur.isNull(0))name=cur.getString(0);if(!cur.isNull(1))length=cur.getLong(1);}}
        if(length<0){try(android.content.res.AssetFileDescriptor afd=getContentResolver().openAssetFileDescriptor(uri,"r")){if(afd!=null)length=afd.getLength();}}
        if(length<0)throw new IOException("This file provider does not expose its size. Save the file locally first.");if(length>MAX)throw new IOException("File exceeds 32 GiB.");
        MessageDigest hash=MessageDigest.getInstance("SHA-256");HttpsURLConnection h=c.open("/api/upload","POST");try{h.setDoOutput(true);h.setRequestProperty("Content-Type","application/octet-stream");h.setRequestProperty("X-File-Name",URLEncoder.encode(name,"UTF-8").replace("+","%20"));h.setFixedLengthStreamingMode(length);
            long done=0,start=SystemClock.elapsedRealtime(),last=0;byte[] buf=new byte[256*1024];try(InputStream in=getContentResolver().openInputStream(uri);OutputStream out=h.getOutputStream()){if(in==null)throw new IOException("Cannot read selected file");int n;while((n=in.read(buf))!=-1){if(cancelled)throw new IOException("Cancelled");out.write(buf,0,n);hash.update(buf,0,n);done+=n;if(SystemClock.elapsedRealtime()-last>250){progress(done,length,start);last=SystemClock.elapsedRealtime();}}}
            if(done!=length)throw new IOException("File length changed");JSONObject result=c.result(h);if(!LinkClient.hex(hash.digest()).equalsIgnoreCase(result.optString("sha256")))throw new IOException("Upload checksum mismatch");progress(done,length,start);
        }finally{h.disconnect();}
    }
    private void download(Uri uri,JSONObject f)throws Exception{
        LinkClient c=client;String id=f.optString("id");if(!id.matches("[a-f0-9]{32}"))throw new IOException("Invalid file identifier");HttpsURLConnection h=c.open("/api/file/"+id,"GET");try{if(h.getResponseCode()!=200)throw new IOException("File no longer available");long total=f.optLong("size"),done=0,start=SystemClock.elapsedRealtime(),last=0;MessageDigest hash=MessageDigest.getInstance("SHA-256");byte[] buf=new byte[256*1024];
            try(InputStream in=h.getInputStream();OutputStream out=getContentResolver().openOutputStream(uri,"wt")){if(out==null)throw new IOException("Cannot save file");int n;while((n=in.read(buf))!=-1){if(cancelled)throw new IOException("Cancelled — saved file may be partial");out.write(buf,0,n);hash.update(buf,0,n);done+=n;if(SystemClock.elapsedRealtime()-last>250){progress(done,total,start);last=SystemClock.elapsedRealtime();}}}
            if(done!=total||!LinkClient.hex(hash.digest()).equalsIgnoreCase(f.optString("sha256")))throw new IOException("Download checksum mismatch — saved file may be partial");progress(done,total,start);
        }finally{h.disconnect();}
    }
}
