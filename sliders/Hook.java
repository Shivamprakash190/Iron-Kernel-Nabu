package dev.iron.sliders;

import android.view.*;
import android.widget.*;
import java.lang.reflect.*;
import de.robv.android.xposed.*;
import de.robv.android.xposed.callbacks.XC_LoadPackage;

public final class Hook implements IXposedHookLoadPackage {
 public void handleLoadPackage(XC_LoadPackage.LoadPackageParam p){
  if(!"com.android.systemui".equals(p.packageName)||android.os.Build.VERSION.SDK_INT!=33)return;
  try{
   Class<?> qs=Class.forName("com.android.systemui.qs.QSPanel",false,p.classLoader);
   Field first=qs.getDeclaredField("mMovableContentStartIndex");first.setAccessible(true);
   Method install=qs.getDeclaredMethod("setBrightnessView",View.class);
   XposedBridge.hookMethod(install,new XC_MethodHook(){
    protected void afterHookedMethod(MethodHookParam h){
     if(h.hasThrowable()||h.thisObject.getClass()!=qs)return;
     LinearLayout panel=(LinearLayout)h.thisObject;
     View original=(View)h.args[0];
     try{
      if(panel.indexOfChild(original)!=0||!(original instanceof LinearLayout))return;
      LinearLayout bright=(LinearLayout)original;
      if(!(bright.getChildAt(0) instanceof SeekBar))return;
      SeekBar slider=(SeekBar)bright.getChildAt(0);
      String tag="iron.qs.media.1";
      LinearLayout old=panel.findViewWithTag(tag);
      if(old!=null&&old.getTag(android.R.id.content)==original)return;
      int index=first.getInt(panel);
      if(index<1||index>panel.getChildCount())return;
      Controls.Media volume=new Controls.Media(panel.getContext());
      LinearLayout row=Controls.row(panel.getContext(),volume,"♪",Controls.dp(panel.getContext(),48));
      row.setTag(tag);row.setTag(android.R.id.content,original);
      row.setVisibility(original.getVisibility());
      ViewTreeObserver.OnPreDrawListener sync=()->{
       if(row.getVisibility()!=bright.getVisibility())row.setVisibility(bright.getVisibility());
       if(row.getAlpha()!=bright.getAlpha())row.setAlpha(bright.getAlpha());
       int target=slider.getWidth();
       if(target>0&&row.getWidth()>0&&volume.getWidth()!=target){
        View note=row.getChildAt(1);int width=row.getWidth()-target-Controls.dp(panel.getContext(),8);
        if(width>=Controls.dp(panel.getContext(),24)&&width!=note.getLayoutParams().width){
         ViewGroup.LayoutParams lp=note.getLayoutParams();lp.width=width;note.setLayoutParams(lp);
        }
       }
       return true;
      };
      row.addOnAttachStateChangeListener(new View.OnAttachStateChangeListener(){
       public void onViewAttachedToWindow(View v){v.getViewTreeObserver().addOnPreDrawListener(sync);}
       public void onViewDetachedFromWindow(View v){if(v.getViewTreeObserver().isAlive())v.getViewTreeObserver().removeOnPreDrawListener(sync);}
      });
      LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,Controls.dp(panel.getContext(),48));
      lp.bottomMargin=Controls.dp(panel.getContext(),10);
      if(old!=null)panel.removeView(old);
      panel.addView(row,1,lp);
      if(old==null)first.setInt(panel,index+1);
      Controls.style(slider);
     }catch(Throwable e){XposedBridge.log(e);}
    }
   });
  }catch(Throwable e){XposedBridge.log(e);}
 }
}