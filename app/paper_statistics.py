import os

from app.config import PAPERS_PATH

from app.config import UPLOAD_FOLDER


def project_statistics():

    papers = []

    for folder in [

        PAPERS_PATH,

        UPLOAD_FOLDER

    ]:

        if os.path.exists(folder):

            for file in os.listdir(folder):

                if file.endswith(".pdf"):

                    papers.append(file)

    return {

        "papers": len(papers),

        "names": papers

    }