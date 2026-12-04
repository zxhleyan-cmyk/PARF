// Draw a rectangle, run Canny, and check for detected edges.
#include <opencv2/core.hpp>
#include <opencv2/imgproc.hpp>
#include <iostream>

int main() {
    cv::Mat image(64, 64, CV_8UC1, cv::Scalar(0));
    cv::rectangle(image, cv::Point(8, 8), cv::Point(56, 56), cv::Scalar(255), -1);
    cv::Mat edges;
    cv::Canny(image, edges, 80.0, 160.0);
    int nonzero = cv::countNonZero(edges);
    std::cout << "OK edges=" << nonzero << "\n";
    return nonzero > 0 ? 0 : 1;
}
