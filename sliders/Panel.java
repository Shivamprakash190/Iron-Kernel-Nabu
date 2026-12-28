package dev.iron.sliders;
import android.app.*;
import android.content.*;
import android.graphics.*;
import android.graphics.drawable.*;
import android.net.Uri;
import android.os.Bundle;
import android.provider.Settings;
import android.view.*;
import android.widget.*;

public final class Panel extends Activity {
 SeekBar brightness;
 TextView help;
 Button action;
 boolean quick;
 int dip(int n){return Controls.dp(this,n);}
 TextView text(String s,int size,int color){
  TextView t=new TextView(this);t.setText(s);t.setTextSize(size);t.setTextColor(color);return t;
 }
 public void onCreate(Bundle b){
  super.onCreate(b);requestWindowFeature(Window.FEATURE_NO_TITLE);
  quick="dev.iron.sliders.QUICK".equals(getIntent().getAction());
  Window w=getWindow();w.setBackgroundDrawable(new ColorDrawable(Color.TRANSPARENT));
  w.setDimAmount(.45f);setFinishOnTouchOutside(true);
  LinearLayout box=new LinearLayout(this);box.setOrientation(LinearLayout.VERTICAL);
  GradientDrawable bg=new GradientDrawable();bg.setColor(0xfa191f2b);bg.setCornerRadius(dip(26));
  box.setBackground(bg);box.setPadding(dip(22),dip(17),dip(22),dip(18));
  LinearLayout title=new LinearLayout(this);title.setGravity(Gravity.CENTER_VERTICAL);
  title.addView(text("Iron Sliders 1.3",20,0xfff1f5ff),new LinearLayout.LayoutParams(0,-2,1));
  TextView close=text("×",26,Controls.BLUE);close.setContentDescription("Close");close.setGravity(Gravity.CENTER);
  close.setOnClickListener(v->finish());title.addView(close,dip(48),dip(48));box.addView(title);
  brightness=new SeekBar(this);Controls.style(brightness);brightness.setMin(1);brightness.setMax(255);
  brightness.setContentDescription("Screen brightness");
  brightness.setOnSeekBarChangeListener(new Controls.Listener(){
   public void onProgressChanged(SeekBar s,int value,boolean user){
    if(user&&Settings.System.canWrite(Panel.this))try{
     Settings.System.putInt(getContentResolver(),Settings.System.SCREEN_BRIGHTNESS,value);
    }catch(SecurityException e){refresh();}
   }
  });
  box.addView(Controls.row(this,brightness,"☀",dip(48)));
  LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.topMargin=dip(10);
  box.addView(Controls.row(this,new Controls.Media(this),"♪",dip(48)),lp);
  help=text("",14,0xffc0cadb);help.setPadding(0,dip(12),0,dip(6));box.addView(help);
  action=new Button(this);action.setAllCaps(false);action.setTextColor(Controls.BLUE);
  action.setOnClickListener(v->{
   try{
    if(!Settings.System.canWrite(this))startActivity(new Intent(Settings.ACTION_MANAGE_WRITE_SETTINGS,Uri.parse("package:"+getPackageName())));
    else if(auto())startActivity(new Intent(Settings.ACTION_DISPLAY_SETTINGS));
    else getSystemService(android.app.StatusBarManager.class).requestAddTileService(new ComponentName(this,Tile.class),"Iron Sliders",Icon.createWithResource(this,R.drawable.controls),getMainExecutor(),r->{});
   }catch(RuntimeException e){Toast.makeText(this,"Open Quick Settings and tap Edit to add Iron Sliders.",Toast.LENGTH_LONG).show();}
  });
  box.addView(action);
  ScrollView scroll=new ScrollView(this);scroll.addView(box);setContentView(scroll);
  w.setLayout(Math.min(dip(530),getResources().getDisplayMetrics().widthPixels-dip(28)),-2);
  if(quick)w.setGravity(Gravity.TOP|Gravity.CENTER_HORIZONTAL);
 }
 boolean auto(){return Settings.System.getInt(getContentResolver(),Settings.System.SCREEN_BRIGHTNESS_MODE,0)==1;}
 void refresh(){
  boolean write=Settings.System.canWrite(this),adaptive=auto();
  brightness.setProgress(Math.max(1,Math.min(255,Settings.System.getInt(getContentResolver(),Settings.System.SCREEN_BRIGHTNESS,128))));
  brightness.setEnabled(write&&!adaptive);brightness.setAlpha(brightness.isEnabled()?1f:.45f);
  help.setText(!write?"Allow changes to system settings to use brightness in this window.":adaptive?"Adaptive brightness is on. Turn it off in Display settings to use this slider.":"This is the popup. For bottom sliders, enable Iron Sliders in Vector for System UI only, reboot and fully expand Quick Settings.");
  action.setText(!write?"Allow brightness control":adaptive?"Display settings":"Add Quick Settings tile");
  help.setVisibility(quick&&write&&!adaptive?View.GONE:View.VISIBLE);action.setVisibility(help.getVisibility());
 }
 protected void onResume(){super.onResume();refresh();}
}