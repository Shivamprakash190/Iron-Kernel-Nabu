package dev.iron.sliders;
import android.content.Intent;
public final class Tile extends android.service.quicksettings.TileService {
 public void onClick(){
  Runnable show=()->startActivityAndCollapse(new Intent(this,Panel.class).setAction("dev.iron.sliders.QUICK").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
  if(isLocked())unlockAndRun(show);else show.run();
 }
}