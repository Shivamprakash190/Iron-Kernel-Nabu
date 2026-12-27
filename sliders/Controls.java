package dev.iron.sliders;

import android.content.*;
import android.graphics.*;
import android.graphics.drawable.Drawable;
import android.media.AudioManager;
import android.os.*;
import android.view.*;
import android.widget.*;

final class Controls {
 static int dp(Context c,int x){return Math.round(c.getResources().getDisplayMetrics().density*x);}
 static final int BLUE=0xffb2c9ec, INK=0xff252a36;
 static final class Track extends Drawable {
  final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
  final float d;
  final SeekBar owner;
  int bucket=-1;
  long lastTick;
  Track(SeekBar bar){owner=bar;d=bar.getResources().getDisplayMetrics().density;}
  public int getIntrinsicHeight(){return Math.round(48*d);}
  protected boolean onLevelChange(int v){
   int next=v/500;
   long now=SystemClock.uptimeMillis();
   if(owner.isPressed() && bucket>=0 && bucket!=next && now-lastTick>=60){
    owner.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);
    lastTick=now;
   }
   bucket=next;
   invalidateSelf();return true;
  }
  public void draw(Canvas c){
   Rect b=getBounds();
   float h=b.height(),w=b.width(),mid=b.exactCenterY(),r=Math.min(18*d,h*.38f);
   if(w<18*d||h<1)return;
   float x=b.left+3*d+(w-6*d)*getLevel()/10000f;
   Path edge=new Path();
   edge.addRoundRect(new RectF(b.left,mid-r,b.right,mid+r),10*d,10*d,Path.Direction.CW);
   int save=c.save(); c.clipPath(edge);
   p.setColor(BLUE);
   if(x>b.left+6*d)c.drawRect(b.left,mid-r,x-6*d,mid+r,p);
   p.setColor(INK);
   if(x<b.right-6*d)c.drawRect(x+6*d,mid-r,b.right,mid+r,p);
   c.restoreToCount(save);p.setColor(BLUE);
   c.drawRoundRect(x-1.8f*d,b.top,x+1.8f*d,b.bottom,2*d,2*d,p);
  }
  public void setAlpha(int a){p.setAlpha(a);}
  public void setColorFilter(ColorFilter f){p.setColorFilter(f);}
  public int getOpacity(){return PixelFormat.TRANSLUCENT;}
 }
 static void style(SeekBar bar){
  bar.setProgressTintList(null);bar.setProgressBackgroundTintList(null);
  bar.setThumb(null);bar.setBackground(null);bar.setPadding(0,0,0,0);
  bar.setMinHeight(dp(bar.getContext(),48));bar.setMaxHeight(dp(bar.getContext(),48));
  bar.setProgressDrawable(new Track(bar));
  bar.setSplitTrack(false);
 }
 static abstract class Listener implements SeekBar.OnSeekBarChangeListener {
  public void onStartTrackingTouch(SeekBar s){s.getParent().requestDisallowInterceptTouchEvent(true);}
  public void onStopTrackingTouch(SeekBar s){s.getParent().requestDisallowInterceptTouchEvent(false);}
 }
 static class Media extends SeekBar implements Runnable {
  final AudioManager audio;
  static final int MUSIC=AudioManager.STREAM_MUSIC;
  boolean registered,dragging;
  final BroadcastReceiver updates=new BroadcastReceiver(){
   public void onReceive(Context c,Intent intent){
    // Always read the current route and stream from Android, never the intent payload.
    scheduleRead();
   }
  };
  void scheduleRead(){removeCallbacks(this);if(!dragging)post(this);}
  void stopListening(){
   removeCallbacks(this);dragging=false;
   if(registered){
    try{getContext().unregisterReceiver(updates);}catch(RuntimeException ignored){}
    registered=false;
   }
  }
  Media(Context c){
   super(c);audio=c.getSystemService(AudioManager.class);
   style(this);setContentDescription("Media volume");
   setMin(audio.getStreamMinVolume(MUSIC));setMax(audio.getStreamMaxVolume(MUSIC));
   setProgress(audio.getStreamVolume(MUSIC));setEnabled(!audio.isVolumeFixed());
   setOnSeekBarChangeListener(new Listener(){
    public void onStartTrackingTouch(SeekBar s){super.onStartTrackingTouch(s);dragging=true;}
    public void onStopTrackingTouch(SeekBar s){super.onStopTrackingTouch(s);dragging=false;scheduleRead();}
    public void onProgressChanged(SeekBar b,int v,boolean user){
     if(user)try{audio.setStreamVolume(MUSIC,v,0);}catch(RuntimeException ignored){setEnabled(false);}
    }
   });
  }
  public void run(){
   removeCallbacks(this);
   if(!isAttachedToWindow()||!isShown()||getWindowVisibility()!=VISIBLE)return;
   if(dragging)return;
   try{
    setMin(audio.getStreamMinVolume(MUSIC)); setMax(audio.getStreamMaxVolume(MUSIC));
    setProgress(audio.isStreamMute(MUSIC)?getMin():audio.getStreamVolume(MUSIC));
    setEnabled(!audio.isVolumeFixed());
   }catch(RuntimeException ignored){return;}
  }
  public void onVisibilityAggregated(boolean visible){
   super.onVisibilityAggregated(visible);
   if(!visible){stopListening();return;}
   if(!registered){
    IntentFilter events=new IntentFilter("android.media.VOLUME_CHANGED_ACTION");
    events.addAction("android.media.STREAM_MUTE_CHANGED_ACTION");
    events.addAction("android.media.STREAM_DEVICES_CHANGED_ACTION");
    try{
     getContext().registerReceiver(updates,events,Context.RECEIVER_NOT_EXPORTED);
     registered=true;
    }catch(RuntimeException ignored){}
   }
   scheduleRead();
  }
  protected void onDetachedFromWindow(){stopListening();super.onDetachedFromWindow();}
 }
 static LinearLayout row(Context c,SeekBar slider,String glyph,int endWidth){
  LinearLayout l=new LinearLayout(c);l.setGravity(Gravity.CENTER_VERTICAL);l.setOrientation(LinearLayout.HORIZONTAL);
  l.addView(slider,new LinearLayout.LayoutParams(0,dp(c,48),1));
  TextView icon=new TextView(c);icon.setText(glyph);icon.setGravity(Gravity.CENTER);
  icon.setTextColor(0xffedf3ff);icon.setTextSize(24);icon.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
  android.graphics.drawable.GradientDrawable bg=new android.graphics.drawable.GradientDrawable();
  bg.setColor(INK);bg.setCornerRadius(dp(c,10));icon.setBackground(bg);
  LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(endWidth,dp(c,36));p.setMarginStart(dp(c,8));
  l.addView(icon,p);return l;
 }
}