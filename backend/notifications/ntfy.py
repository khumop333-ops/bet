"""

EdgeFootball AI

Notification Engine

Version 0.1.0

"""

import os
import re
import urllib.request
import urllib.error



from datetime import datetime
from zoneinfo import ZoneInfo




APP_NAME = "EdgeFootball AI"
VERSION = "0.1.0"



TIMEZONE = ZoneInfo("Africa/Johannesburg")




def get_local_time():

    return datetime.now(TIMEZONE)



def send_notification(

    title,

    message,

    priority=3,

    tags="soccer"

):

    """

    Send an Android notification through ntfy.

    """



    topic = os.getenv("NTFY_TOPIC", "").strip()



    if not topic:

        raise ValueError(

            "NTFY_TOPIC is missing from GitHub Secrets."

        )



    if not re.fullmatch(

        r"[a-zA-Z0-9_-]{1,64}",

        topic

    ):

        raise ValueError(

            "Invalid ntfy topic format."

        )



    if priority not in range(1, 6):

        raise ValueError(

            "Priority must be between 1 and 5."

        )



    url = f"https://ntfy.sh/{topic}"



    headers = {

        "Title": title,

        "Priority": str(priority),

        "Tags": tags,

        "Content-Type": "text/plain; charset=utf-8"

    }



    request = urllib.request.Request(

        url=url,

        data=message.encode("utf-8"),

        headers=headers,

        method="POST"

    )



    try:

        with urllib.request.urlopen(

            request,

            timeout=30

        ) as response:



            if not 200 <= response.status < 300:

                raise RuntimeError(

                    "Notification request failed."

                )



        print("Notification accepted by ntfy.")



    except urllib.error.HTTPError as error:

        raise RuntimeError(

            f"ntfy returned HTTP status {error.code}."

        ) from None



    except urllib.error.URLError:

        raise RuntimeError(

            "Unable to connect to ntfy."

        ) from None



 

def system_test():



    current_time = get_local_time()



    message = (

        "SYSTEM CHECK\n\n"

        f"Platform: {APP_NAME}\n"

        f"Version: {VERSION}\n"

        "Cloud run: Worked\n"

        "Phone alerts: Connected\n"

        "Mode: Practice only (no real money)\n"

        "Money: ZAR (South African rand)\n"

        "Time zone: South Africa\n\n"

        f"Date: {current_time:%d %B %Y}\n"

        f"Time: {current_time:%H:%M:%S}\n\n"

        "Step 1 connection test finished."

    )



    send_notification(

        title="EdgeFootball AI - System Test",

        message=message,

        priority=3,

        tags="soccer,white_check_mark"

    )



 

if __name__ == "__main__":



    print("=" * 40)

    print("EDGEFOOTBALL AI")

    print("NOTIFICATION ENGINE")

    print("=" * 40)



    system_test()



    print("System test completed.")
