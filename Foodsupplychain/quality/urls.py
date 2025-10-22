from django.urls import path
from quality import views


urlpatterns = [
       path('quality_register/',views.qu_register,name="qu_register"),
       path('qu_login/',views.qu_login,name="qu_login"),
       path('qu_home/',views.qu_home,name="qu_home"),
       path('details/',views.details,name="details"),
       path('qu_encrypt/',views.qu_encrypt,name="qu_encrypt"),
       path('q_getkey/<str:id>/',views.q_getkey,name="q_getkey"),
       path('q_check_key/<str:id>/',views.q_check_key,name="q_check_key"),
       path('q_analyze/',views.q_analyze,name="q_analyze"),
       path('qu_analyze/',views.qu_analyze,name="qu_analyze"),
       path('qu_calculate/<str:id>/',views.qu_calculate,name="qu_calculate"),
       path('q_report/',views.q_report,name="q_report"),
       path('qu_report/',views.qu_report,name="qu_report"),
       path('qu_generate_pdf/<str:id>/',views.qu_generate_pdf,name="qu_generate_pdf"),
       path('qu_logout/',views.qu_logout,name="qu_logout"),

]